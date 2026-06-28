"""
增强版差旅规划 Agent —— 核心模块。

核心能力：
1. ReAct 推理循环（Thought → Action → Observation → ...）
2. 多 Agent 协作（偏好提取 + 预算管理 + 规划执行）
3. 动态行程调整（用户中途修改需求时重新规划）
4. 约束满足验证（预算/时间/偏好全链路检查）
"""

from __future__ import annotations

import json
import logging
import re
from datetime import datetime, timedelta
from typing import Any, Optional

from src.preference_agent import PreferenceAgent
from src.budget_agent import BudgetAgent
from src.tools import (
    query_flights,
    query_hotels,
    query_restaurants,
    recommend_attractions,
    get_attraction_details,
    query_trains,
)

logger = logging.getLogger(__name__)


class EnhancedTravelAgent:
    """
    增强版差旅规划 Agent。

    接受用户自然语言需求，输出完整的行程规划。
    """

    def __init__(
        self,
        llm_model: Any,
        max_react_steps: int = 8,
        max_total_steps: int = 64,
    ):
        """
        Args:
            llm_model: 实现了 .chat(messages) 方法的 LLM 实例
            max_react_steps: 单日最大 ReAct 推理步数
            max_total_steps: 全程最大推理步数（防止无限循环）
        """
        self.llm = llm_model
        self.preference_agent = PreferenceAgent(llm_model)
        self.max_react_steps = max_react_steps
        self.max_total_steps = max_total_steps
        self.conversation_history: list[dict[str, str]] = []
        self.total_steps_used = 0

        # 工具映射（action_type → 函数）
        self.tool_registry: dict[str, Any] = {
            "query_flights": query_flights,
            "query_trains": query_trains,
            "query_hotels": query_hotels,
            "query_restaurants": query_restaurants,
            "recommend_attractions": recommend_attractions,
            "query_attraction_details": get_attraction_details,
        }

    def plan(self, user_request: str) -> dict[str, Any]:
        """
        主入口：接收用户需求，返回完整行程规划。

        Args:
            user_request: 用户自然语言需求
            e.g. "帮我规划7月15日到7月20日去云南旅行，总预算8000元，
                 喜欢自然风光，不吃辣"

        Returns:
            包含 itinerary / budget_summary / total_cost / constraint_check 的字典
        """
        self.conversation_history.append({"role": "user", "content": user_request})
        logger.info(f"[EnhancedAgent] 开始规划: {user_request[:60]}...")

        # Step 1: 偏好提取
        prefs = self.preference_agent.extract(user_request)
        logger.info(f"[EnhancedAgent] 提取偏好: {prefs}")

        # Step 2: 预算分配
        total_budget = prefs.get("total_budget", 5000)
        if total_budget <= 0:
            logger.warning("[EnhancedAgent] 预算未指定或为0，使用默认值 5000 元")
            total_budget = 5000
            prefs["total_budget"] = total_budget

        budget = BudgetAgent(total_budget=total_budget)
        budget.allocate()

        # Step 3: ReAct 推理循环 —— 多日规划
        days = prefs.get("duration", 3)
        itinerary = []
        # 跨天去重集合（按 ID 去重）
        used_attractions: set[str] = set()
        used_restaurants: set[str] = set()
        used_hotels: set[str] = set()
        # 出发地与目的地的长程交通只需一次（首日 outbound、末日 inbound）
        used_outbound: bool = False
        used_inbound: bool = False

        for day in range(1, days + 1):
            if self.total_steps_used >= self.max_total_steps:
                logger.warning(
                    f"[EnhancedAgent] 已达到最大步数 {self.max_total_steps}，提前终止"
                )
                break

            day_plan = self._plan_single_day(
                day=day,
                prefs=prefs,
                budget=budget,
                used_attractions=used_attractions,
                used_restaurants=used_restaurants,
                used_hotels=used_hotels,
            )
            itinerary.append(day_plan)

        # Step 4: 约束验证
        constraint_check = self._verify_constraints(itinerary, prefs, budget)

        result = {
            "itinerary": itinerary,
            "budget_summary": budget.summary(),
            "total_cost": sum(budget.spent.values()),
            "constraint_check": constraint_check,
            "preferences": prefs,
        }

        self.conversation_history.append({
            "role": "assistant",
            "content": json.dumps(result, ensure_ascii=False)[:500],
        })

        logger.info(
            f"[EnhancedAgent] 规划完成，共 {self.total_steps_used} 步，"
            f"总花费 {result['total_cost']:.0f} 元"
        )
        return result

    def _plan_single_day(
        self,
        day: int,
        prefs: dict[str, Any],
        budget: BudgetAgent,
        seed_day_plan: Optional[dict[str, Any]] = None,
        used_attractions: Optional[set[str]] = None,
        used_restaurants: Optional[set[str]] = None,
        used_hotels: Optional[set[str]] = None,
    ) -> dict[str, Any]:
        """
        单日行程规划：每天需要确定交通、景点、餐食、住宿。

        内部实现完整 ReAct 推理循环：
        Thought → Action（调用工具）→ Observation → ...

        如果传入了 seed_day_plan（来自 adjust_plan 的原 day），
        则复用其中的 transport/hotel/meals —— 只重跑用户要求改的部分，
        避免对 budget.record 重复累加。

        used_attractions / used_restaurants / used_hotels 跨天去重集合，
        防止多日推荐同一景点/餐厅/酒店。
        """
        # 计算当日日期
        start_date_str = prefs.get("date", "2026-07-01")
        try:
            start_date = datetime.strptime(start_date_str, "%Y-%m-%d")
        except ValueError:
            start_date = datetime(2026, 7, 1)

        day_date = (start_date + timedelta(days=day - 1)).strftime("%Y-%m-%d")

        # 复用 seed_day_plan 的字段（保留原 transport/hotel/meals）
        if seed_day_plan:
            day_plan: dict[str, Any] = {
                "day": day,
                "date": day_date,
                "transport": dict(seed_day_plan.get("transport") or {}),
                "morning": dict(seed_day_plan.get("morning") or {}),
                "afternoon": dict(seed_day_plan.get("afternoon") or {}),
                "evening": dict(seed_day_plan.get("evening") or {}),
                "hotel": dict(seed_day_plan.get("hotel") or {}),
                "meals": {
                    slot: dict(seed_day_plan.get("meals", {}).get(slot) or {})
                    for slot in ("breakfast", "lunch", "dinner")
                },
                "react_trace": [],
                "status": "planned",
            }
        else:
            day_plan = {
                "day": day,
                "date": day_date,
                "transport": {},
                "morning": {},
                "afternoon": {},
                "evening": {},
                "hotel": {},
                "meals": {"breakfast": {}, "lunch": {}, "dinner": {}},
                "react_trace": [],
                "status": "planned",
            }

        # ── ReAct 推理循环 ────────────────────────────────────────
        # 根据已有 day_plan 字段初始化 state，让 ReAct 跳过已填部分
        state = "start"
        if seed_day_plan:
            if day_plan.get("transport"):
                state = "transport_done"
            if day_plan.get("hotel"):
                state = "hotel_done"
            if (day_plan.get("morning") or {}).get("attraction") or \
               (day_plan.get("afternoon") or {}).get("attraction"):
                state = "attraction_done"
            meals_count = sum(
                1 for m in (day_plan.get("meals") or {}).values()
                if m
            )
            if meals_count >= 2:
                state = "meals_done"
            elif meals_count >= 1:
                state = "meals_done"  # 至少一顿，再补几道

        for step in range(self.max_react_steps):
            self.total_steps_used += 1

            # 构造 ReAct prompt
            prompt = self._build_react_prompt(day_plan, prefs, state)
            trace_entry: dict[str, Any] = {"step": step + 1, "state": state}

            try:
                response = self.llm.chat(messages=[{"role": "user", "content": prompt}])
                llm_output = self._parse_react_response(response)
                trace_entry["thought"] = llm_output.get("thought", "")
                trace_entry["action_raw"] = llm_output.get("action_raw", "")
            except Exception as e:
                logger.warning(f"[ReAct] LLM 响应解析失败: {e}")
                llm_output = {"action_type": "FINISH", "action_params": {}}
                trace_entry["thought"] = f"解析失败: {e}"

            action_type = llm_output.get("action_type", "FINISH")
            action_params = llm_output.get("action_params", {})

            # 记录 action（不含观察，先留空）
            trace_entry["action"] = f"{action_type}({action_params})"

            if action_type == "FINISH" or state == "done":
                trace_entry["observation"] = "规划完成"
                day_plan["react_trace"].append(trace_entry)
                break

            # ── 执行工具调用 ────────────────────────────────────
            obs = self._execute_action(
                action_type, action_params, prefs, budget, day_plan,
                day_num=day,
                used_attractions=used_attractions,
                used_restaurants=used_restaurants,
                used_hotels=used_hotels,
            )
            trace_entry["observation"] = obs

            # ── 状态流转 ────────────────────────────────────────
            state = self._advance_state(state, action_type, day_plan)

            # 检查是否所有必要项目已安排
            # —— 方案 1.1 修复：seed_day_plan 模式下不要立即判 done
            #     否则 ReAct 0 步就返回，day_plan 字段完全是原 seed 的复制，
            #     跟"和原来一样"的现象直接相关。
            if self._is_day_complete(day_plan, prefs, day) and not seed_day_plan:
                state = "done"

            day_plan["react_trace"].append(trace_entry)

        # ── 收尾：确保每日至少有一个景点 ───────────────────────
        if not day_plan["morning"].get("attraction") and not day_plan["afternoon"].get("attraction"):
            try:
                attractions = recommend_attractions(city=prefs.get("destination", ""))
                if attractions:
                    # 跨天去重
                    used_ids = used_attractions if used_attractions is not None else set()
                    available = [
                        a for a in attractions
                        if a.get("attraction_id") and a.get("attraction_id") not in used_ids
                    ] or attractions
                    idx = (day - 1) % len(available)
                    chosen = available[idx]
                    day_plan["morning"]["attraction"] = chosen
                    budget.record(
                        "attraction",
                        chosen.get("ticket_price", 0) * prefs.get("travelers", 1),
                    )
            except Exception as e:
                logger.warning(f"[Day {day}] 补充景点失败: {e}")

        # ── 收尾：保证第 1 天有去程交通（兜底） ────────────
        transport = day_plan.get("transport") or {}
        if day == 1 and not transport.get("outbound"):
            try:
                from src.tools import query_flights, query_trains
                origin = prefs.get("origin", "北京")
                destination = prefs.get("destination", "")
                date = day_plan["date"]
                transport_pref = prefs.get("transport_preference", "any")
                chosen = None
                if transport_pref in ("any", "flight", "plane"):
                    flights = query_flights(origin=origin, destination=destination, date=date)
                    if flights:
                        chosen = flights[0]
                        budget.record("flight", chosen.get("price", 0))
                if not chosen and transport_pref in ("any", "train"):
                    trains = query_trains(origin=origin, destination=destination, date=date)
                    if trains:
                        chosen = trains[0]
                        budget.record("train", chosen.get("price", 0))
                if not chosen:
                    flights = query_flights(origin=origin, destination=destination, date=date)
                    if flights:
                        chosen = flights[0]
                        budget.record("flight", chosen.get("price", 0))
                if chosen:
                    transport["outbound"] = chosen
                    day_plan["transport"] = transport
                    logger.info(f"[Day {day}] 兜底补去程交通: {chosen.get('flight_no') or chosen.get('train_no')} ¥{chosen.get('price')}")
            except Exception as e:
                logger.warning(f"[Day {day}] 兜底去程失败: {e}")

        # ── 收尾：保证最后一天有回程交通（如果 ReAct 循环里没查到） ──
        total_days = max(prefs.get("duration", day), day)
        transport = day_plan.get("transport") or {}
        if day == total_days and not transport.get("inbound"):
            try:
                from src.tools import query_flights, query_trains
                transport_pref = prefs.get("transport_preference", "any")
                origin = prefs.get("origin", "北京")
                destination = prefs.get("destination", "")
                date = day_plan["date"]
                chosen = None
                if transport_pref in ("any", "flight", "plane"):
                    flights = query_flights(origin=origin, destination=destination, date=date)
                    if flights:
                        chosen = flights[0]
                        budget.record("flight", chosen.get("price", 0))
                if not chosen and transport_pref in ("any", "train"):
                    trains = query_trains(origin=origin, destination=destination, date=date)
                    if trains:
                        chosen = trains[0]
                        budget.record("train", chosen.get("price", 0))
                if not chosen:
                    flights = query_flights(origin=origin, destination=destination, date=date)
                    if flights:
                        chosen = flights[0]
                        budget.record("flight", chosen.get("price", 0))
                if chosen:
                    transport["inbound"] = chosen
                    day_plan["transport"] = transport
                    logger.info(f"[Day {day}] 兜底补回程交通: {chosen.get('flight_no') or chosen.get('train_no')} ¥{chosen.get('price')}")
            except Exception as e:
                logger.warning(f"[Day {day}] 兜底回程失败: {e}")

        # ── 防御性：每个槽位只记账一次（防止 LLM 反复调用同一工具重复 record）──
        transport_final = day_plan.get("transport") or {}
        if transport_final.get("outbound") and not transport_final.get("_outbound_charged"):
            transport_final["_outbound_charged"] = True
        if transport_final.get("inbound") and not transport_final.get("_inbound_charged"):
            transport_final["_inbound_charged"] = True
        day_plan["transport"] = transport_final

        return day_plan

    def _build_react_prompt(
        self,
        day_plan: dict[str, Any],
        prefs: dict[str, Any],
        state: str,
    ) -> str:
        """构造 ReAct 推理 prompt。"""
        # 将已有规划转为文本（截断避免过长）
        plan_summary = json.dumps(day_plan, ensure_ascii=False)
        if len(plan_summary) > 800:
            plan_summary = plan_summary[:800] + "...(已截断)"

        return f"""你是一个差旅规划助手，正在规划第 {day_plan['day']} 天（{day_plan['date']}）的行程。

当前状态：{state}
已有规划：
{plan_summary}

【交通规则】
- 第 1 天：必须调用 query_flights 或 query_trains 安排去程（outbound）
- 中间天数：不需要长程交通，市内活动即可
- 最后一天（{prefs.get('duration', '?')} 天）：必须调用 query_flights 或 query_trains 安排回程（inbound）
- 请根据当前天数决定是否调用交通工具

请遵循 ReAct 模式推理下一步：

1. Thought: 分析当前状态，判断下一步应该做什么（只规划当前欠缺的部分）
2. Action: 从以下工具中选择一个（JSON格式）
   - query_flights(origin, destination, date, seat_class)  查询航班
   - query_trains(origin, destination, date, train_type)   查询火车
   - query_hotels(city, star, max_price)                   查询酒店
   - query_restaurants(city, cuisine, max_price)             查询餐厅
   - recommend_attractions(city, sort_by)                  推荐景点
   - query_attraction_details(attraction_id)                 景点详情
   - "FINISH"                                                当所有必要项目已规划时输出

3. Output（严格JSON，不要其他内容）：
{{"thought": "分析", "action_type": "工具名或FINISH", "action_params": {{...}}}}

用户偏好：
- 目的地：{prefs.get('destination', '待定')}
- 旅行风格：{prefs.get('travel_style', 'normal')}
- 酒店最低星级：{prefs.get('hotel_star', 3)}
- 每日预算上限：{prefs.get('total_budget', 5000) / max(prefs.get('duration', 1), 1):.0f}元
- 饮食禁忌：{prefs.get('dietary_restrictions', [])}
- 交通偏好：{prefs.get('transport_preference', 'any')}
- 出发城市：{prefs.get('origin', '北京')}
"""

    def _parse_react_response(self, response: str) -> dict[str, Any]:
        """从 LLM 响应中解析 ReAct 输出。"""
        # 尝试提取 JSON
        match = re.search(r"\{.*\}", response, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError:
                pass

        # 降级：按关键词匹配
        response_lower = response.lower()
        if "finish" in response_lower or "完成" in response:
            return {"action_type": "FINISH", "action_params": {}, "thought": response}
        if "航班" in response or "flight" in response_lower:
            return {"action_type": "query_flights", "action_params": {}, "thought": response}
        if "火车" in response or "train" in response_lower:
            return {"action_type": "query_trains", "action_params": {}, "thought": response}
        if "酒店" in response or "hotel" in response_lower:
            return {"action_type": "query_hotels", "action_params": {}, "thought": response}
        if "餐厅" in response or "restaurant" in response_lower:
            return {"action_type": "query_restaurants", "action_params": {}, "thought": response}
        if "景点" in response or "attraction" in response_lower:
            return {"action_type": "recommend_attractions", "action_params": {}, "thought": response}

        return {"action_type": "FINISH", "action_params": {}, "thought": response, "action_raw": response}

    # ─────────────────────────────────────────────────────────────────
    # 方案 2：精准差分调整 —— 不重跑 ReAct 循环，只按 modify_type/user_mod
    #         调用对应工具，把 day_plan 字段做最小化更新。
    # ─────────────────────────────────────────────────────────────────

    def _adjust_single_day(
        self,
        day_plan: dict[str, Any],
        prefs: dict[str, Any],
        budget: BudgetAgent,
        modification: dict[str, Any],
        user_mod: str,
    ) -> dict[str, Any]:
        """
        按用户修改意图，对一天做最小化精准调整。

        Args:
            day_plan: 原 day_plan（已被 seed 复用 transport/hotel/meals/attractions）
            prefs: 当前偏好（已根据 modify_type / user_mod 调整）
            budget: BudgetAgent（含原 plan 的 spent 累计）
            modification: LLM 解析的 modification dict
            user_mod: 用户原文

        Returns:
            调整后的 day_plan（只更新被改动的字段）
        """
        um = (user_mod or "").strip()
        city = prefs.get("destination") or day_plan.get("hotel", {}).get("city", "")
        if not city:
            city = ""
        modify_type = modification.get("modify_type", "other")
        duration = prefs.get("duration", 5)
        cur_day = day_plan.get("day", 1)

        # —— 触发判断 —— 按 user_mod 关键词决定调哪些工具
        trigger_hotel = any(k in um for k in (
            "酒店", "星级", "民宿", "升级", "降级", "便宜", "省钱",
            "经济", "降预算", "降本", "豪华", "高端", "奢侈",
        ))
        trigger_restaurant = any(k in um for k in (
            "餐", "馆", "菜", "餐厅", "吃", "饭", "日料", "川菜",
            "火锅", "西餐", "粤菜", "湘菜", "海鲜", "小吃",
        ))
        trigger_attraction = any(k in um for k in (
            "景点", "游", "看", "加", "去", "博物馆", "寺", "庙",
            "公园", "山", "海", "古镇", "文化", "古迹",
        ))

        # 兜底：change_budget / change_style 一定触发酒店+餐厅
        if modify_type in ("change_budget", "change_style"):
            trigger_hotel = True
            trigger_restaurant = True
        # change_destination 不在这里处理 —— 由 Step 3 改 prefs.destination，
        # 然后走整体重跑（_plan_single_day 不带 seed）

        actions_taken: list[str] = []

        # —— 1. 重选酒店 ——
        if trigger_hotel:
            hotel_alloc = budget.allocated.get("hotel", 0)
            hotel_spent = budget.spent.get("hotel", 0)
            nights_total = max(duration - 1, 1)
            nights_left = max(nights_total - cur_day + 1, 1)
            max_price = max((hotel_alloc - hotel_spent) / max(nights_left, 1), 0)

            try:
                hotels = query_hotels(
                    city=city,
                    star=prefs.get("hotel_star", 3),
                    max_price=max_price,
                )
                if hotels:
                    chosen = self._select_best_hotel(hotels, budget, prefs)
                    if chosen:
                        old_hotel = day_plan.get("hotel") or {}
                        old_price = float(old_hotel.get("price_per_night", old_hotel.get("price", 0)) or 0)
                        new_price = float(chosen.get("price", 0) or 0)
                        # 调整 budget.spent.hotel（不能简单累加 —— 减去旧 + 加新）
                        budget.spent["hotel"] = budget.spent.get("hotel", 0) - old_price + new_price
                        # 保留原 hotel 的 nights 字段（如果有的话）
                        if "nights" in old_hotel:
                            chosen = {**chosen, "nights": old_hotel["nights"]}
                        day_plan["hotel"] = chosen
                        actions_taken.append(
                            f"hotel: {old_hotel.get('name','-')[:10]}→{chosen.get('name','-')[:10]} "
                            f"(¥{old_price:.0f}→¥{new_price:.0f})"
                        )
            except Exception as e:
                logger.warning(f"[Day {cur_day}] adjust hotel 失败: {e}")

        # —— 2. 重选餐厅 ——
        if trigger_restaurant:
            food_alloc = budget.allocated.get("food", 0)
            food_spent = budget.spent.get("food", 0)
            days_left = max(duration - cur_day + 1, 1)
            meals_left = max(days_left * 3, 1)
            max_food_per_meal = max((food_alloc - food_spent) / meals_left, 0)

            # 提取新 cuisine
            cuisine = None
            m = re.search(r"换家?\s*(.+?)(?:馆|店|餐厅)?$", um)
            if m:
                cuisine = m.group(1).strip()
            elif "日料" in um:
                cuisine = "日料"
            elif "川菜" in um or "四川" in um:
                cuisine = "川菜"
            elif "粤菜" in um or "广东" in um:
                cuisine = "粤菜"
            elif "西餐" in um:
                cuisine = "西餐"
            elif "火锅" in um:
                cuisine = "火锅"

            try:
                restaurants = query_restaurants(
                    city=city, cuisine=cuisine, max_price=max_food_per_meal,
                )
                if restaurants:
                    chosen = self._select_best_restaurant(restaurants, budget, prefs)
                    if chosen:
                        travelers = prefs.get("travelers", 1)
                        slot = self._assign_meal_slot(day_plan)
                        old_meal = (day_plan.get("meals") or {}).get(slot) or {}
                        old_cost = float(old_meal.get("cost", old_meal.get("price_per_person", 0)) or 0)
                        new_cost_per_person = float(chosen.get("price_per_person", 0) or 0)
                        new_cost = new_cost_per_person * travelers
                        budget.spent["food"] = budget.spent.get("food", 0) - old_cost + new_cost
                        day_plan.setdefault("meals", {})[slot] = chosen
                        actions_taken.append(
                            f"meals.{slot}: {old_meal.get('name','-')[:10]}→{chosen.get('name','-')[:10]}"
                        )
            except Exception as e:
                logger.warning(f"[Day {cur_day}] adjust restaurant 失败: {e}")

        # —— 3. 重选/追加景点 ——
        if trigger_attraction:
            try:
                attractions = recommend_attractions(city=city)
                if attractions:
                    # round-robin 轮转：避免每天重复同一个景点
                    n = len(attractions)
                    idx = (cur_day - 1) % n
                    chosen = attractions[idx]
                    # 选择当前空闲的 slot
                    morning = day_plan.get("morning") or {}
                    afternoon = day_plan.get("afternoon") or {}
                    if not morning.get("attraction"):
                        slot = "morning"
                        old_attr = morning.get("attraction") or {}
                    elif not afternoon.get("attraction"):
                        slot = "afternoon"
                        old_attr = afternoon.get("attraction") or {}
                        chosen = attractions[(cur_day) % n]  # afternoon 用下一个
                    else:
                        # 都已经有景点 —— 替换下午的
                        slot = "afternoon"
                        old_attr = afternoon.get("attraction") or {}

                    travelers = prefs.get("travelers", 1)
                    old_ticket = float(old_attr.get("ticket_price", 0) or 0)
                    new_ticket = float(chosen.get("ticket_price", 0) or 0)
                    new_cost = new_ticket * travelers
                    budget.spent["attraction"] = budget.spent.get("attraction", 0) - old_ticket + new_ticket
                    day_plan[slot] = {**day_plan[slot], "attraction": chosen}
                    actions_taken.append(
                        f"attraction.{slot}: {old_attr.get('name','-')[:10]}→{chosen.get('name','-')[:10]}"
                    )
            except Exception as e:
                logger.warning(f"[Day {cur_day}] adjust attraction 失败: {e}")

        day_plan["adjust_actions"] = actions_taken
        return day_plan

    def _execute_action(
        self,
        action_type: str,
        action_params: dict[str, Any],
        prefs: dict[str, Any],
        budget: BudgetAgent,
        day_plan: dict[str, Any],
        day_num: int = 1,
        used_attractions: Optional[set[str]] = None,
        used_restaurants: Optional[set[str]] = None,
        used_hotels: Optional[set[str]] = None,
    ) -> str:
        """执行单个工具调用。

        transport 策略：
        - day_num == 1：查去程（outbound）
        - day_num == total_days：查回程（inbound）
        - 中间天：不查长程交通，已在调用侧由 _is_day_complete 放过
        """
        tool_func = self.tool_registry.get(action_type)
        if not tool_func:
            return f"未知工具类型: {action_type}"

        try:
            city = prefs.get("destination", "")
            origin = prefs.get("origin", "北京")
            date = day_plan["date"]
            travelers = prefs.get("travelers", 1)
            total_days = max(prefs.get("duration", 1), 1)

            if action_type == "query_flights":
                # 中间天不重复买机票，直接跳过
                is_first = day_num == 1
                is_last = day_num == total_days
                if not (is_first or is_last):
                    return "中间天无需长程机票，已跳过"
                results = tool_func(origin=origin, destination=city, date=date)
                if results:
                    chosen = self._select_best_flight(results, prefs)
                    slot = "outbound" if is_first else "inbound"
                    # 防御性去重：slot 已有数据时只换内容、不重复记账
                    if day_plan["transport"].get(slot):
                        day_plan["transport"][slot] = chosen
                        return f"航班({slot})已存在，更新为: {chosen.get('flight_no')} {chosen.get('airline')} ¥{chosen.get('price')}"
                    day_plan["transport"][slot] = chosen
                    budget.record("flight", chosen.get("price", 0))
                    return f"航班({slot}): {chosen.get('flight_no')} {chosen.get('airline')} ¥{chosen.get('price')}"
                return "未找到可用航班"

            elif action_type == "query_trains":
                is_first = day_num == 1
                is_last = day_num == total_days
                if not (is_first or is_last):
                    return "中间天无需长程火车，已跳过"
                results = tool_func(origin=origin, destination=city, date=date)
                if results:
                    chosen = self._select_best_train(results, prefs)
                    slot = "outbound" if is_first else "inbound"
                    if day_plan["transport"].get(slot):
                        day_plan["transport"][slot] = chosen
                        return f"火车({slot})已存在，更新为: {chosen.get('train_no')} ¥{chosen.get('price')}"
                    day_plan["transport"][slot] = chosen
                    budget.record("train", chosen.get("price", 0))
                    return f"火车({slot}): {chosen.get('train_no')} {chosen.get('train_type')} ¥{chosen.get('price')}"
                return "未找到可用火车"

            elif action_type == "query_hotels":
                # 按预算分配 + 剩余夜数动态算 max_price，强制不超支
                hotel_alloc = budget.allocated.get("hotel", 0)
                hotel_spent = budget.spent.get("hotel", 0)
                _nights_total = max(prefs.get("duration", 5) - 1, 1)
                _nights_left = max(_nights_total - day_num + 1, 1)
                hotel_remaining = max(
                    hotel_alloc - hotel_spent, 0
                ) / max(_nights_left, 1)
                results = tool_func(
                    city=city,
                    star=prefs.get("hotel_star", 3),
                    max_price=hotel_remaining,
                )
                if results:
                    # 跨天去重
                    used_hids = used_hotels if used_hotels is not None else set()
                    available = [
                        h for h in results
                        if h.get("hotel_id") and h.get("hotel_id") not in used_hids
                    ] or results
                    chosen = available[(day_num - 1) % len(available)]
                    day_plan["hotel"] = chosen
                    budget.record("hotel", chosen.get("price", 0))
                    if used_hotels is not None and chosen.get("hotel_id"):
                        used_hotels.add(chosen["hotel_id"])
                    return f"酒店: {chosen.get('name')} {chosen.get('star')}星 ¥{chosen.get('price')}/晚"
                return "未找到符合条件的酒店"

            elif action_type == "query_restaurants":
                cuisine = action_params.get("cuisine")
                # 餐饮预算上限：人均 <= food_remaining / (剩余天数*3)
                food_alloc = budget.allocated.get("food", 0)
                food_spent = budget.spent.get("food", 0)
                _days_left = max(prefs.get("duration", 5) - day_num + 1, 1)
                _meals_left = _days_left * 3
                food_per_meal = max(
                    (food_alloc - food_spent) / max(_meals_left, 1), 0
                )
                results = tool_func(
                    city=city, cuisine=cuisine, max_price=food_per_meal,
                )
                if results:
                    # 跨天去重
                    used_rids = used_restaurants if used_restaurants is not None else set()
                    available = [
                        r for r in results
                        if r.get("restaurant_id") and r.get("restaurant_id") not in used_rids
                    ] or results
                    chosen = available[(day_num - 1) % len(available)]
                    slot = self._assign_meal_slot(day_plan)
                    day_plan["meals"][slot] = chosen
                    per_meal = chosen.get("price_per_person", 0) * travelers
                    budget.record("food", per_meal)
                    if used_restaurants is not None and chosen.get("restaurant_id"):
                        used_restaurants.add(chosen["restaurant_id"])
                    return f"餐厅({slot}): {chosen.get('name')} ({chosen.get('cuisine')}) ¥{chosen.get('price_per_person')}/人"
                return "未找到符合条件的餐厅"

            elif action_type == "recommend_attractions":
                results = tool_func(city=city)
                if results:
                    # 跨天去重 + round-robin
                    used_ids = used_attractions if used_attractions is not None else set()
                    # 过滤掉已用过的
                    available = [
                        r for r in results
                        if r.get("attraction_id") and r.get("attraction_id") not in used_ids
                    ]
                    if not available:
                        # 全部用过了 —— 兜底放回所有结果（但选择不再严格轮转）
                        available = results
                    n = len(available)
                    idx = (day_num - 1) % n
                    chosen = available[idx]
                    slot = "morning" if day_plan["morning"].get("attraction") is None else "afternoon"
                    day_plan[slot]["attraction"] = chosen
                    budget.record(
                        "attraction",
                        chosen.get("ticket_price", 0) * travelers,
                    )
                    # 记入已用集合
                    if used_attractions is not None and chosen.get("attraction_id"):
                        used_attractions.add(chosen["attraction_id"])
                    return f"景点({slot}): {chosen.get('name')} 评分{chosen.get('rating')} ¥{chosen.get('ticket_price')}"
                return "未找到景点信息"

            elif action_type == "query_attraction_details":
                attr = day_plan["morning"].get("attraction") or day_plan["afternoon"].get("attraction")
                if attr:
                    attr_id = attr.get("attraction_id") or action_params.get("attraction_id")
                    if attr_id:
                        details = get_attraction_details(attr_id)
                        return f"详情: {details.get('name')} - 建议游玩: {details.get('suggested_duration', '未知')}"
                return "无景点可查详情"

        except Exception as e:
            logger.error(f"[工具执行] {action_type} 失败: {e}")
            return f"工具执行异常: {e}"

        return "未知工具"

    def _select_best_flight(
        self, flights: list[dict[str, Any]], prefs: dict[str, Any]
    ) -> dict[str, Any]:
        """选择最合适的航班。"""
        if not flights:
            return {}

        transport_pref = prefs.get("transport_preference", "any")
        style = prefs.get("travel_style", "normal")

        # luxury 优先商务舱/头等舱
        if style == "luxury":
            for cls in ["business", "first"]:
                candidates = [f for f in flights if f.get("seat_class") == cls]
                if candidates:
                    candidates.sort(key=lambda x: x.get("price", float("inf")))
                    return candidates[0]

        # 默认按价格排序选经济舱
        economy = [f for f in flights if f.get("seat_class") in ("economy", None, "")]
        candidates = economy if economy else flights
        candidates.sort(key=lambda x: x.get("price", float("inf")))
        return candidates[0]

    def _select_best_train(
        self, trains: list[dict[str, Any]], prefs: dict[str, Any]
    ) -> dict[str, Any]:
        """选择最合适的火车。"""
        if not trains:
            return {}

        style = prefs.get("travel_style", "normal")

        if style == "luxury":
            # 优先高铁一等座或商务座
            for t_type in ["G", "D"]:
                candidates = [t for t in trains if t.get("train_type") == t_type]
                if candidates:
                    candidates.sort(key=lambda x: x.get("price", float("inf")))
                    return candidates[0]

        # 默认选最快的高铁
        trains.sort(key=lambda x: x.get("duration_hours", 999))
        return trains[0]

    def _select_best_hotel(
        self,
        hotels: list[dict[str, Any]],
        budget: BudgetAgent,
        prefs: dict[str, Any],
    ) -> dict[str, Any]:
        """从候选酒店中选择最合适的。"""
        if not hotels:
            return {}
        style = prefs.get("travel_style", "normal")
        min_star = prefs.get("hotel_star", 3)
        travelers = prefs.get("travelers", 1)

        # 过滤
        candidates = [
            h for h in hotels
            if h.get("star", 0) >= min_star
        ]
        if not candidates:
            candidates = hotels

        if style == "luxury":
            candidates.sort(key=lambda x: x.get("rating", 0), reverse=True)
        else:
            candidates.sort(key=lambda x: x.get("price", float("inf")))

        return candidates[0]

    def _select_best_restaurant(
        self,
        restaurants: list[dict[str, Any]],
        budget: BudgetAgent,
        prefs: dict[str, Any],
    ) -> dict[str, Any]:
        """从候选餐厅中选择最合适的。"""
        if not restaurants:
            return {}
        dietary = prefs.get("dietary_restrictions", [])

        # 过滤饮食禁忌
        candidates = [
            r for r in restaurants
            if not any(diet in r.get("cuisine", "") for diet in dietary)
        ]
        if not candidates:
            candidates = restaurants

        # 优先高评分
        candidates.sort(key=lambda x: x.get("rating", 0), reverse=True)
        return candidates[0]

    def _assign_meal_slot(self, day_plan: dict[str, Any]) -> str:
        """分配餐食槽位。"""
        slots = ["breakfast", "lunch", "dinner"]
        for slot in slots:
            if not day_plan["meals"][slot]:
                return slot
        return "lunch"

    def _advance_state(
        self, current_state: str, action_type: str, day_plan: dict[str, Any]
    ) -> str:
        """根据已执行动作推进状态机。

        中间天数不需要长程交通（去/回程只发生在第 1 天和最后一天）。
        """
        if action_type == "FINISH":
            return "done"

        transport = day_plan.get("transport") or {}
        has_outbound = bool(transport.get("outbound"))
        has_inbound = bool(transport.get("inbound"))
        has_any_transport = has_outbound or has_inbound
        hotel_done = bool(day_plan.get("hotel"))
        attraction_done = bool(
            day_plan["morning"].get("attraction") or day_plan["afternoon"].get("attraction")
        )
        meals_done = sum(1 for m in day_plan["meals"].values() if m) >= 2

        # 其它三件事齐全 + 已有任意交通 → done
        all_done = attraction_done and hotel_done and meals_done
        if all_done and has_any_transport:
            return "done"

        if has_outbound:
            return "transport_done"
        if has_inbound:
            return "transport_done"
        if action_type in ("query_hotels",):
            return "hotel_done"
        elif action_type == "recommend_attractions":
            return "attraction_done"
        elif action_type in ("query_restaurants",):
            return "meals_done"

        return current_state

    def _is_day_complete(
        self, day_plan: dict[str, Any], prefs: dict[str, Any], day_num: int
    ) -> bool:
        """判断单日规划是否完整。

        transport 只在第 1 天（去程 outbound）和最后一天（回程 inbound）才要求，
        中间天数为市内活动，无需长程交通。
        """
        total_days = max(prefs.get("duration", day_num), day_num)
        # 第 1 天要求去程，最后一天要求回程，中间天数不要求长程交通
        is_first_day = day_num == 1
        is_last_day = day_num == total_days

        transport = day_plan.get("transport") or {}
        transport_required = is_first_day or is_last_day
        transport_done = bool(transport.get("outbound") or transport.get("inbound"))
        transport_ok = not transport_required or transport_done

        attraction = bool(
            day_plan["morning"].get("attraction") or day_plan["afternoon"].get("attraction")
        )
        # 最后一天不强制住宿（退房走人）
        hotel = bool(day_plan.get("hotel")) or is_last_day
        # 餐数下限提升到 2 餐（避免漏餐）
        meals = sum(1 for m in day_plan["meals"].values() if m) >= 2

        return transport_ok and attraction and hotel and meals

    def _verify_constraints(
        self,
        itinerary: list[dict[str, Any]],
        prefs: dict[str, Any],
        budget: BudgetAgent,
    ) -> dict[str, Any]:
        """验证行程是否满足所有约束。"""
        checks: dict[str, Any] = {
            "budget_ok": True,
            "dietary_ok": True,
            "hotel_star_ok": True,
            "transport_ok": True,
            "warnings": [],
        }

        total_cost = sum(budget.spent.values())
        if total_cost > budget.total_budget:
            checks["budget_ok"] = False
            checks["warnings"].append(
                f"总花费 {total_cost:.0f} 元超出预算 {budget.total_budget:.0f} 元"
            )

        for day_plan in itinerary:
            # 酒店星级
            hotel = day_plan.get("hotel", {})
            min_star = prefs.get("hotel_star", 3)
            if hotel and hotel.get("star", 0) < min_star:
                checks["hotel_star_ok"] = False
                checks["warnings"].append(
                    f"第 {day_plan['day']} 天酒店星级 {hotel.get('star')} 低于偏好 {min_star} 星"
                )

            # 饮食禁忌
            dietary = prefs.get("dietary_restrictions", [])
            for meal_name, meal in day_plan.get("meals", {}).items():
                if meal and meal.get("cuisine", ""):
                    for item in dietary:
                        if item in meal.get("cuisine", ""):
                            checks["dietary_ok"] = False
                            checks["warnings"].append(
                                f"第 {day_plan['day']} 天 {meal_name} 包含禁忌: {item}"
                            )

        return checks

    def adjust_plan(
        self,
        current_plan: dict[str, Any],
        user_modification: str,
        prefs: Optional[dict[str, Any]] = None,
        budget: Optional[BudgetAgent] = None,
    ) -> dict[str, Any]:
        """
        动态调整：当用户中途修改需求时（如"第3天改去杭州"），
        智能地重新规划受影响的行程片段，同时保留未受影响的部分。

        Args:
            current_plan: 当前行程规划结果
            user_modification: 用户修改的自然语言描述
            prefs: 用户偏好字典（可选）
            budget: 预算管理实例（可选）

        Returns:
            调整后的完整行程规划
        """
        # Step 1: 解析修改意图
        parse_prompt = f"""用户对当前行程做了以下修改请求：
"{user_modification}"

请分析并以JSON格式输出：
{{
  "modify_type": "change_destination | change_budget | change_duration | change_style | other",
  "target_days": [受影响的日期列表，如 [3]],
  "new_destination": "如果改了目的地，新目的地是什么",
  "new_budget": "如果改了预算，新预算是多少（数字）",
  "description": "修改的自然语言描述"
}}
"""
        try:
            response = self.llm.chat(messages=[{"role": "user", "content": parse_prompt}])
            match = re.search(r"\{.*\}", response, re.DOTALL)
            modification = json.loads(match.group()) if match else {}
        except Exception:
            modification = {"modify_type": "other", "target_days": [], "description": user_modification}

        # Step 2: 克隆原计划（标记保留/重新规划）
        new_itinerary: list[dict[str, Any]] = []
        target_days = modification.get("target_days") or []
        if not isinstance(target_days, list):
            target_days = []

        for day_plan in current_plan.get("itinerary", []):
            if day_plan["day"] in target_days:
                day_plan["status"] = "needs_rerun"
            else:
                day_plan["status"] = "preserved"
            new_itinerary.append(day_plan)

        # Step 3: 处理偏好和预算变更
        prefs = dict(prefs or {})
        if modification.get("new_destination"):
            prefs["destination"] = modification["new_destination"]

        # B-extra: 根据 user_modification 文本调整 prefs，让重规划结果真正反映用户意图
        um = (user_modification or "").strip()

        # ——「酒店升 X 星」 / 「酒店降到 X 星」 ——
        m = re.search(r"酒店[升到到至]?\s*(\d+)\s*星", um)
        if m:
            prefs["hotel_star"] = int(m.group(1))
        m = re.search(r"(\d+)\s*星", um)
        if m and "hotel_star" not in prefs:
            # 兜底：纯「5 星」「3 星」也识别为酒店星级
            try:
                star_int = int(m.group(1))
                if 1 <= star_int <= 5:
                    prefs["hotel_star"] = star_int
            except (ValueError, TypeError):
                pass

        # ——「改便宜点」/ 「省钱」/ 「降预算」 —— 调整 travel_style 为经济
        if any(k in um for k in ("便宜", "省钱", "经济", "降预算", "低价", "省点")):
            prefs["travel_style"] = "budget"

        # ——「升级」/ 「豪华」/ 「商务舱」 —— travel_style 提升
        if any(k in um for k in ("豪华", "高端", "奢侈")):
            prefs["travel_style"] = "luxury"

        # ——「加个...」/ 「加...」 —— 增加景点
        # （modify_type=other 时，重规划时会重跑 attractions tool，自然增加候选）

        # ——「换家川菜馆」/ 「换...」 —— 重置 cuisine 偏好
        m = re.search(r"换家?\s*(.+?)(?:馆|店|餐厅)?$", um)
        if m:
            prefs["preferred_cuisine"] = m.group(1).strip()

        # 计算「保留天」的总开销（从 day_plan 真实字段聚合，避开 budget_agent 类别键差异）
        def _day_cost(d: dict[str, Any]) -> float:
            """从一天的 plan 中聚合各类开销，不依赖 budget.record 的类别键。"""
            cost = 0.0
            # 交通（去程 + 可能的回程）
            tr = d.get("transport") or {}
            if isinstance(tr, dict):
                cost += float(tr.get("price", 0) or 0)
                if isinstance(tr.get("outbound"), dict):
                    cost += float(tr["outbound"].get("price", 0) or 0)
                if isinstance(tr.get("return"), dict):
                    cost += float(tr["return"].get("price", 0) or 0)
            # 景点（morning/afternoon/evening 各自可能是 {attraction: {...}} 或直接 {...}）
            for slot in ("morning", "afternoon", "evening"):
                slot_data = d.get(slot)
                if not slot_data:
                    continue
                # 兼容两种结构：{attraction: {...}} 或直接是 {...}
                payload = slot_data.get("attraction") if isinstance(slot_data, dict) and "attraction" in slot_data else slot_data
                if isinstance(payload, dict):
                    cost += float(payload.get("ticket_price", 0) or payload.get("cost", 0) or payload.get("price", 0) or 0)
            # 酒店（按 price_per_night * nights 计）
            h = d.get("hotel") or {}
            if isinstance(h, dict) and h:
                ppp = float(h.get("price_per_night", 0) or h.get("price", 0) or 0)
                nights = int(h.get("nights", 1) or 1)
                cost += ppp * nights
            # 餐饮（breakfast/lunch/dinner）
            for slot in ("breakfast", "lunch", "dinner"):
                m = (d.get("meals") or {}).get(slot)
                if isinstance(m, dict) and m:
                    cost += float(m.get("cost", 0) or m.get("price_per_person", 0) or 0)
            return cost

        preserved_cost = sum(
            _day_cost(d) for d in new_itinerary
            if d.get("status") == "preserved"
        )

        if not prefs:
            prefs = current_plan.get("preferences", {})

        # ── Step 3.5: B3 兜底 —— modify_type 是「整体类变更」但 LLM 没给 target_days 时，默认全部重规划
        _GLOBAL_MODIFY_TYPES = {"change_budget", "change_style", "change_duration"}
        if not target_days and modification.get("modify_type") in _GLOBAL_MODIFY_TYPES:
            target_days = [d["day"] for d in new_itinerary if d.get("status") == "preserved"]
            modification["target_days_filled"] = True  # 标记：LLM 没填，是兜底补的
            # 把这些天的 status 从 preserved 改为 needs_rerun
            new_itinerary = [
                {**d, "status": "needs_rerun"} if d["day"] in target_days else d
                for d in new_itinerary
            ]

        # ── Step 3.6: budget 处理 —— 透传优先，否则从 current_plan 重建，否则兜底
        if budget is None:
            budget_summary = current_plan.get("budget_summary", {}) or {}
            bs_total = float(budget_summary.get("total_budget", 0) or 0)
            if bs_total <= 0:
                bs_total = float((prefs or {}).get("total_budget", 5000) or 5000)
            budget = BudgetAgent(total_budget=bs_total)
            budget.allocate()
            # 从 budget_summary 反推已有 spent（按类别）
            for cat, info in (budget_summary.get("category_details") or {}).items():
                spent_v = float((info or {}).get("spent", 0) or 0)
                if spent_v > 0:
                    budget.record(cat, spent_v)
            # 如果 category_details 反推不全（缺类别），用 preserved_cost 作为兜底累加到 attraction
            spent_total = sum(budget.spent.values())
            if spent_total <= 0 and preserved_cost > 0:
                budget.record("preserved", preserved_cost)
        else:
            # 调用方传了 budget —— 但只更新 total_budget，不重置 spent（保留已记录的）
            pass

        # 如果 LLM 解析出"新预算"，更新 budget.total_budget 并重分配
        if modification.get("new_budget"):
            try:
                budget.total_budget = float(modification["new_budget"])
                budget.allocated = {}
                budget.allocate()
            except (TypeError, ValueError):
                pass

        # Step 4: 重新规划受影响的天数
        # —— 方案 2 精准差分：按 modify_type 选择策略
        #     - change_destination → 走 _plan_single_day 不带 seed（完全重跑）
        #     - 其他 → 走 _adjust_single_day（精准差分，不重跑 ReAct）
        seed_by_day = {
            d.get("day"): d for d in current_plan.get("itinerary", [])
        }
        modify_type = modification.get("modify_type", "other")
        for day in target_days:
            seed = dict(seed_by_day.get(day, {}))  # 复制避免污染原 plan
            if modify_type == "change_destination":
                # 改目的地必须完全重跑（城市变了，旧字段都失效）
                rerun_plan = self._plan_single_day(day, prefs, budget)
            else:
                # 精准差分：不重跑 ReAct，只调相关工具
                rerun_plan = self._adjust_single_day(
                    seed, prefs, budget, modification, user_modification,
                )
            rerun_plan["status"] = "replanned"
            rerun_plan["modification_reason"] = modification.get("description", "")

            # 替换原有的
            new_itinerary = [
                dp if dp["day"] != day else rerun_plan
                for dp in new_itinerary
            ]

        # Step 5: 重新排序
        new_itinerary.sort(key=lambda x: x["date"])

        # Step 6: 重新验证约束
        constraint_check = self._verify_constraints(new_itinerary, prefs, budget)
        constraint_check["modification_applied"] = modification

        # B4: 补齐返回字段（让详情页/导出能正常工作）
        bs = budget.summary()
        return {
            "destination": prefs.get("destination"),
            "origin": prefs.get("origin"),
            "title": (
                f"{prefs.get('destination', '未知目的地')} "
                f"{prefs.get('duration', len(new_itinerary))}日游"
            ),
            "react_trace": [],  # 微调不重跑完整 ReAct，留空数组
            "itinerary": new_itinerary,
            "budget_summary": bs,
            "total_cost": float(bs.get("total_spent", 0) or sum(budget.spent.values())),
            "constraint_check": constraint_check,
            "preferences": prefs,
            "modification_summary": modification,
        }
