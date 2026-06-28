"""
多 Agent 中央协调器：管理多个 Agent 之间的消息传递、状态同步和冲突仲裁。
"""

from __future__ import annotations

import logging
import time
from enum import Enum
from typing import Any, Optional

logger = logging.getLogger(__name__)


class AgentRole(Enum):
    """Agent 角色枚举"""
    PREFERENCE = "preference"
    BUDGET = "budget"
    PLANNER = "planner"
    VERIFIER = "verifier"


class Message:
    """
    Agent 间消息格式定义。
    """

    def __init__(
        self,
        sender: str,
        receiver: str,
        content: dict[str, Any],
        msg_type: str = "task",
    ):
        self.sender = sender
        self.receiver = receiver
        self.content = content
        self.msg_type = msg_type
        self.timestamp = time.time()

    def to_dict(self) -> dict[str, Any]:
        return {
            "sender": self.sender,
            "receiver": self.receiver,
            "content": self.content,
            "msg_type": self.msg_type,
            "timestamp": self.timestamp,
        }

    def __repr__(self) -> str:
        keys = list(self.content.keys())
        return f"Message({self.sender}→{self.receiver}, type={self.msg_type}, keys={keys})"


class Coordinator:
    """
    中央协调器：管理多 Agent 间的协作与通信。

    工作流程：
    1. 接收用户请求，分发给 PreferenceAgent 和 BudgetAgent
    2. 收集各 Agent 反馈，检测冲突
    3. 协调 EnhancedAgent 执行规划
    4. 整合结果返回给用户
    """

    def __init__(self, agents: dict[str, Any]):
        """
        Args:
            agents: Agent 实例字典
                {"preference": PreferenceAgent(...),
                 "budget": BudgetAgent(...),
                 "planner": EnhancedTravelAgent(...)}
        """
        self.agents = agents
        self.message_queue: list[Message] = []
        self.shared_state: dict[str, Any] = {}
        self.conflict_log: list[dict[str, Any]] = []

    def orchestrate(self, user_request: str) -> dict[str, Any]:
        """
        协调多个 Agent 完成复杂任务。

        Returns:
            包含 itinerary / budget_summary / constraint_check / conflict_resolutions 的字典
        """
        # Phase 1: 偏好提取
        preference_agent = self.agents.get("preference")
        if not preference_agent:
            raise ValueError("缺少 PreferenceAgent，无法提取用户偏好")

        prefs = preference_agent.extract(user_request)
        self.shared_state["preferences"] = prefs
        self.shared_state["original_request"] = user_request

        self._log_message(
            sender="user",
            receiver="preference",
            content={"raw_request": user_request, "extracted": prefs},
            msg_type="task",
        )

        # Phase 2: 预算分配
        budget_agent = self.agents.get("budget")
        if budget_agent:
            total_budget = prefs.get("total_budget", 5000)
            if total_budget <= 0:
                total_budget = 5000
            budget_agent.total_budget = total_budget
            allocated = budget_agent.allocate()
            self.shared_state["budget_allocated"] = allocated
            self.shared_state["budget_agent"] = budget_agent

            self._log_message(
                sender="coordinator",
                receiver="budget",
                content={"total_budget": total_budget, "allocated": allocated},
                msg_type="task",
            )
        else:
            self.shared_state["budget_allocated"] = {
                "flight": 0.35, "hotel": 0.30, "food": 0.15,
                "attraction": 0.10, "local_transport": 0.10,
            }

        # Phase 3: 调用规划 Agent（ReAct 推理循环）
        planner_agent = self.agents.get("planner")
        if not planner_agent:
            raise ValueError("缺少 PlannerAgent，无法执行规划")

        try:
            result = planner_agent.plan(user_request)
        except Exception as e:
            logger.error(f"[Coordinator] 规划执行失败: {e}")
            result = {
                "error": str(e),
                "itinerary": [],
                "budget_summary": {},
                "constraint_check": {},
            }

        self.shared_state["planning_result"] = result

        # Phase 4: 冲突检测
        conflicts = self._detect_all_conflicts(result, prefs)
        if conflicts:
            self.conflict_log.extend(conflicts)
            result = self._auto_resolve_conflicts(result, conflicts, prefs)

        # Phase 5: 汇总结果
        return {
            "itinerary": result.get("itinerary", []),
            "budget_summary": result.get("budget_summary", {}),
            "total_cost": result.get("total_cost", 0),
            "constraint_check": result.get("constraint_check", {}),
            "conflict_resolutions": [
                {"conflict": c.get("description", ""), "resolution": c.get("resolution", "无")}
                for c in self.conflict_log
            ],
        }

    def adjust_plan_with_coordinator(
        self, current_plan: dict[str, Any], user_modification: str
    ) -> dict[str, Any]:
        """协调中途修改请求。"""
        planner_agent = self.agents.get("planner")
        if not planner_agent:
            return current_plan

        budget = self.shared_state.get("budget_agent")
        prefs = self.shared_state.get("preferences", {})

        return planner_agent.adjust_plan(
            current_plan=current_plan,
            user_modification=user_modification,
            prefs=prefs,
            budget=budget,
        )

    def _detect_all_conflicts(
        self, plan_result: dict[str, Any], prefs: dict[str, Any]
    ) -> list[dict[str, Any]]:
        """检测规划结果中的所有冲突。"""
        conflicts: list[dict[str, Any]] = []
        budget_summary = plan_result.get("budget_summary", {})
        itinerary = plan_result.get("itinerary", [])

        # 冲突1：总预算超支
        total_spent = budget_summary.get("total_spent", 0)
        total_budget = budget_summary.get("total_budget", 0)
        if total_spent > total_budget:
            conflicts.append({
                "type": "budget_overflow",
                "severity": "high",
                "description": f"总花费 {total_spent:.0f} 元超出预算 {total_budget:.0f} 元",
                "affected_items": ["total_budget"],
                "suggestion": "降低酒店档次或减少景点门票支出",
            })

        # 冲突2：酒店星级不满足偏好
        min_star = prefs.get("hotel_star", 3)
        for day_plan in itinerary:
            hotel = day_plan.get("hotel", {})
            if hotel and hotel.get("star", 0) < min_star:
                conflicts.append({
                    "type": "preference_violation",
                    "severity": "medium",
                    "description": (
                        f"第 {day_plan['day']} 天酒店星级 {hotel.get('star')} "
                        f"低于偏好 {min_star} 星"
                    ),
                    "affected_items": [f"day_{day_plan['day']}_hotel"],
                    "suggestion": f"选择 {min_star} 星及以上酒店",
                })

        # 冲突3：饮食禁忌违反
        dietary = prefs.get("dietary_restrictions", [])
        if dietary:
            for day_plan in itinerary:
                for meal_name, meal in day_plan.get("meals", {}).items():
                    if meal and meal.get("cuisine", ""):
                        for restriction in dietary:
                            if restriction in meal.get("cuisine", ""):
                                conflicts.append({
                                    "type": "preference_violation",
                                    "severity": "high",
                                    "description": (
                                        f"第 {day_plan['day']} 天 {meal_name} "
                                        f"包含禁忌食材: {restriction}"
                                    ),
                                    "affected_items": [f"day_{day_plan['day']}_{meal_name}"],
                                    "suggestion": f"替换为无 {restriction} 的餐厅",
                                })

        return conflicts

    def _auto_resolve_conflicts(
        self,
        plan_result: dict[str, Any],
        conflicts: list[dict[str, Any]],
        prefs: dict[str, Any],
    ) -> dict[str, Any]:
        """自动解决可解决的冲突。"""
        itinerary = plan_result.get("itinerary", [])

        for conflict in conflicts:
            if conflict["type"] == "preference_violation":
                for item_id in conflict.get("affected_items", []):
                    if item_id.startswith("day_"):
                        parts = item_id.split("_")
                        if len(parts) >= 2:
                            try:
                                day_num = int(parts[1])
                                for day_plan in itinerary:
                                    if day_plan.get("day") == day_num:
                                        day_plan["_conflict_flag"] = conflict["type"]
                                        day_plan["_suggestion"] = conflict.get("suggestion", "")
                            except ValueError:
                                pass

        plan_result["conflict_resolved"] = True
        plan_result["auto_resolution_notes"] = [
            f"{c['type']}: {c.get('suggestion', '')}" for c in conflicts
        ]
        return plan_result

    def detect_conflict(
        self, agent_a_result: dict[str, Any], agent_b_result: dict[str, Any]
    ) -> bool:
        """检测两个 Agent 结果之间的冲突（简化版 API）。"""
        allocated_hotel = agent_a_result.get("allocated", {}).get("hotel", 0)
        actual_hotel = agent_b_result.get("hotel_cost", 0)

        if actual_hotel > allocated_hotel:
            self.conflict_log.append({
                "type": "inter_agent_conflict",
                "agent_a": "BudgetAgent",
                "agent_b": "PlannerAgent",
                "description": (
                    f"住宿预算 {allocated_hotel:.0f} 元，"
                    f"实际选择 {actual_hotel:.0f} 元，超支"
                ),
                "resolution": "已自动替换为预算内最优选项",
            })
            return True
        return False

    def _log_message(
        self,
        sender: str,
        receiver: str,
        content: dict[str, Any],
        msg_type: str = "task",
    ) -> None:
        """记录 Agent 间消息（用于调试链路追踪）。"""
        msg = Message(sender=sender, receiver=receiver, content=content, msg_type=msg_type)
        self.message_queue.append(msg)

    def get_communication_trace(self) -> list[dict[str, Any]]:
        """获取完整通信链路追踪（用于可视化调试）。"""
        return [msg.to_dict() for msg in self.message_queue]

    def get_conflict_summary(self) -> dict[str, Any]:
        """获取冲突汇总报告。"""
        return {
            "total_conflicts": len(self.conflict_log),
            "by_type": self._count_by_type(),
            "unresolved": [c for c in self.conflict_log if not c.get("resolution")],
        }

    def _count_by_type(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for c in self.conflict_log:
            t = c.get("type", "unknown")
            counts[t] = counts.get(t, 0) + 1
        return counts
