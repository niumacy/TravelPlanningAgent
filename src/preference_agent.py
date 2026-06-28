"""用户偏好提取 Agent：从自然语言输入中提取结构化偏好约束。"""

from __future__ import annotations

import json
import logging
import re
from typing import Any, Optional

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """你是一个差旅偏好提取专家。
用户会描述他的旅行需求，请从自然语言中提取以下信息并以JSON格式输出：
- destination: 目的地城市（或省份/地区名称）
- origin: 出发城市（若未指定，设为"自动推断"）
- duration: 旅行天数（整数，从日期差或描述中推断）
- total_budget: 总预算（元，整数，若未指定设为0）
- date: 出发日期（YYYY-MM-DD格式，若未指定设为"待定"）
- hotel_star: 偏好酒店星级（1-5整数，未指定则设为3）
- dietary_restrictions: 饮食禁忌列表（如无填空列表）
- transport_preference: 交通偏好（"flight"/"train"/"any"，未指定则"any"）
- travel_style: 旅行风格（"budget"/"normal"/"luxury"，未指定则"normal"）
- travelers: 出行人数（整数，未指定则1）
- special_requirements: 其他特殊需求（如有）

重要规则：
1. 所有字段必须有值，不要返回null
2. budget若未提及，设为0（表示无预算约束）
3. duration从日期差或"X天X晚"等描述中推断
4. date格式必须为YYYY-MM-DD，若只有月份则设为该月1日
5. 如果用户说"不去某地"、"不吃辣"等否定描述，也要纳入constraints中"""

# 默认偏好（当 LLM 提取失败时使用）
DEFAULT_PREFERENCES: dict[str, Any] = {
    "destination": "待定",
    "origin": "自动推断",
    "duration": 3,
    "total_budget": 0,
    "date": "待定",
    "hotel_star": 3,
    "dietary_restrictions": [],
    "transport_preference": "any",
    "travel_style": "normal",
    "travelers": 1,
    "special_requirements": "",
}


class PreferenceAgent:
    """
    从用户输入中提取结构化偏好。

    支持：
    - 直接 LLM 提取（高准确性）
    - 规则快速提取（无需 API 调用）
    - 混合模式：先用规则，再用 LLM 补充
    """

    def __init__(self, llm_model: Any):
        """
        Args:
            llm_model: 实现了 .chat(messages) 方法的 LLM 实例
        """
        self.llm = llm_model
        self._last_extraction: Optional[dict] = None

    def extract(self, user_text: str, use_llm: bool = True) -> dict[str, Any]:
        """
        从用户文本中提取偏好。

        Args:
            user_text: 用户自然语言描述
            use_llm: 是否使用 LLM 提取（False 则用规则快速提取）

        Returns:
            结构化偏好字典
        """
        if not user_text or not user_text.strip():
            return self._default_prefs()

        if use_llm:
            return self._extract_with_llm(user_text)
        else:
            return self._extract_with_rules(user_text)

    def _extract_with_llm(self, user_text: str) -> dict[str, Any]:
        """使用 LLM 提取偏好（主要方法）。"""
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_text},
        ]

        try:
            response = self.llm.chat(
                messages=messages,
                response_format={"type": "json_object"},
            )

            # 兼容处理：支持字符串响应或对象响应
            if isinstance(response, str):
                raw_text = response
            elif hasattr(response, "choices") and response.choices:
                raw_text = response.choices[0].message.content
            elif hasattr(response, "content"):
                raw_text = response.content
            else:
                raw_text = str(response)

            # 解析 JSON
            prefs = self._parse_llm_response(raw_text)
            self._last_extraction = prefs
            return prefs

        except json.JSONDecodeError as e:
            logger.warning(f"LLM 返回格式错误，fallback 到规则提取: {e}")
            return self._extract_with_rules(user_text)

        except Exception as e:
            logger.error(f"偏好提取失败: {e}，fallback 到规则提取")
            return self._extract_with_rules(user_text)

    def _parse_llm_response(self, response: str) -> dict[str, Any]:
        """从 LLM 响应中解析偏好字典。"""
        # 尝试提取 JSON 块
        match = re.search(r"\{.*\}", response, re.DOTALL)
        if not match:
            raise ValueError(f"无法从响应中提取 JSON: {response[:200]}")

        raw = json.loads(match.group())

        # 合并默认值，确保所有字段存在
        prefs = {**DEFAULT_PREFERENCES}
        for key, value in raw.items():
            if value is not None and value != "":
                prefs[key] = value

        # 类型修正
        prefs["duration"] = self._to_int(prefs.get("duration", 3))
        prefs["total_budget"] = self._to_float(prefs.get("total_budget", 0))
        prefs["hotel_star"] = self._to_int(prefs.get("hotel_star", 3), min_val=1, max_val=5)
        prefs["travelers"] = self._to_int(prefs.get("travelers", 1), min_val=1)

        return prefs

    def _extract_with_rules(self, user_text: str) -> dict[str, Any]:
        """
        基于规则的快速偏好提取（不需要 API 调用）。
        作为 LLM 提取失败时的 fallback。
        """
        prefs = self._default_prefs()

        # 目的地（第一个城市名）
        cities = ["北京", "上海", "广州", "深圳", "成都", "杭州", "西安", "重庆",
                  "云南", "西藏", "新疆", "海南", "福建", "江苏", "浙江", "山东",
                  "大理", "丽江", "昆明", "凤凰", "黄山", "张家界", "九寨沟", "拉萨"]
        for city in cities:
            if city in user_text:
                prefs["destination"] = city
                break

        # 天数
        days_match = re.search(r"(\d+)天", user_text)
        if days_match:
            prefs["duration"] = int(days_match.group(1))

        # 预算
        budget_match = re.search(r"(\d+)\s*元", user_text)
        if budget_match:
            prefs["total_budget"] = float(budget_match.group(1))

        # 出发日期（简化）
        month_match = re.search(r"(\d{1,2})月", user_text)
        if month_match:
            month = int(month_match.group(1))
            prefs["date"] = f"2026-{month:02d}-01"

        # 酒店星级
        star_map = {"五星": 5, "5星": 5, "四星": 4, "4星": 4, "三星": 3, "3星": 3}
        for keyword, star in star_map.items():
            if keyword in user_text:
                prefs["hotel_star"] = star
                break

        # 饮食禁忌
        restrictions = ["辣", "辣", "海鲜", "牛羊肉", "清真", "素食", "甜食"]
        found = [r for r in restrictions if r in user_text]
        if found:
            prefs["dietary_restrictions"] = list(set(found))

        # 交通偏好
        if "高铁" in user_text or "火车" in user_text:
            prefs["transport_preference"] = "train"
        elif "飞机" in user_text or "航班" in user_text:
            prefs["transport_preference"] = "flight"

        # 旅行风格
        if "豪华" in user_text or "奢华" in user_text:
            prefs["travel_style"] = "luxury"
        elif "经济" in user_text or "省钱" in user_text or "穷游" in user_text:
            prefs["travel_style"] = "budget"

        self._last_extraction = prefs
        return prefs

    @staticmethod
    def _default_prefs() -> dict[str, Any]:
        return {k: v for k, v in DEFAULT_PREFERENCES.items()}

    @staticmethod
    def _to_int(value: Any, min_val: int = None, max_val: int = None) -> int:
        """安全转换为整数。"""
        try:
            result = int(float(value))
            if min_val is not None:
                result = max(result, min_val)
            if max_val is not None:
                result = min(result, max_val)
            return result
        except (ValueError, TypeError):
            return 3

    @staticmethod
    def _to_float(value: Any) -> float:
        """安全转换为浮点数，负数预算修正为0。"""
        try:
            result = float(value)
            if result < 0:
                result = 0.0
            return result
        except (ValueError, TypeError):
            return 0.0
