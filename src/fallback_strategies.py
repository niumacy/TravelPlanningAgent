"""边界情况降级策略：定义系统在异常场景下的优雅降级行为。"""

from __future__ import annotations

import logging
from typing import Any, Optional

logger = logging.getLogger(__name__)


class FallbackStrategies:
    """边界情况降级策略集合"""

    # 邻近大城市映射（当直达航班不可用时）
    NEARBY_CITY_MAP: dict[str, str] = {
        "丽江": "昆明",
        "大理": "昆明",
        "西双版纳": "昆明",
        "黄山": "合肥",
        "凤凰": "长沙",
        "张家界": "长沙",
        "九寨沟": "成都",
        "敦煌": "兰州",
        "秦皇岛": "北京",
        "承德": "北京",
    }

    @staticmethod
    def when_no_flight_found(
        origin: str, destination: str, date: str, prefs: dict[str, Any]
    ) -> dict[str, Any]:
        """
        场景：查不到航班（如偏远城市）。

        策略：
        1. 尝试查询相邻大城市的航班
        2. 尝试查询火车作为替代
        3. 返回"无法到达"的明确提示
        """
        fallback_city = FallbackStrategies.NEARBY_CITY_MAP.get(destination, "")
        suggestion_parts = [
            f"从{origin}到{destination}暂无可用航班。",
        ]
        if fallback_city:
            suggestion_parts.append(f"建议飞往{fallback_city}后换乘地面交通前往{destination}。")
        suggestion_parts.append("或者考虑改坐火车出行。")

        return {
            "status": "flight_not_found",
            "original_destination": destination,
            "suggestion": " ".join(suggestion_parts),
            "fallback_action": "try_train",
            "alternative_params": {
                "origin": origin,
                "destination": destination,
                "date": date,
            },
        }

    @staticmethod
    def when_budget_too_low(
        total_budget: float, duration: int, prefs: dict[str, Any]
    ) -> dict[str, Any]:
        """
        场景：用户预算明显不足以覆盖任何可行方案。

        策略：给出最低可行预算估算 + 建议
        """
        min_nights = max(duration - 1, 0)
        min_flight = 300  # 最便宜单程估算
        min_hotel_per_night = 80
        min_food_per_day = 40

        estimated_min = (
            min_flight * 2
            + min_hotel_per_night * min_nights
            + min_food_per_day * duration
        )

        gap = estimated_min - total_budget

        suggestions = []
        if gap > 0:
            suggestions.append(f"根据您的旅行天数，最少需要约 {estimated_min:.0f} 元。")
            suggestions.append(f"您的预算缺口约 {gap:.0f} 元。")
        suggestions.append("建议：1) 降低目的地等级；2) 缩短行程天数；3) 选择火车替代航班。")

        return {
            "status": "budget_insufficient",
            "user_budget": total_budget,
            "estimated_minimum": estimated_min,
            "gap": max(gap, 0),
            "suggestion": " ".join(suggestions),
        }

    @staticmethod
    def when_conflicting_constraints(prefs: dict[str, Any]) -> dict[str, Any]:
        """
        场景：用户约束互相冲突（如"全程高铁"+"3天从北京到拉萨"）。

        策略：识别冲突，给出最接近的可行方案
        """
        conflicts: list[str] = []

        if prefs.get("transport_preference") == "train":
            long_distance_pairs: dict[tuple[str, str], int] = {
                ("北京", "广州"): 8,
                ("北京", "昆明"): 10,
                ("北京", "拉萨"): 40,
                ("上海", "拉萨"): 48,
                ("广州", "北京"): 8,
            }
            pair = (prefs.get("origin", ""), prefs.get("destination", ""))
            duration = prefs.get("duration", 0)
            if pair in long_distance_pairs:
                required_hours = long_distance_pairs[pair]
                if duration < 3 and required_hours >= 24:
                    conflicts.append(
                        f"从{pair[0]}到{pair[1]}高铁需要约 {required_hours} 小时，"
                        f"3天行程时间紧张，建议考虑航班。"
                    )

        if prefs.get("travel_style") == "luxury" and prefs.get("total_budget", 0) < 5000:
            conflicts.append(
                "豪华风格旅行与当前预算不匹配，建议提高预算或降低风格要求。"
            )

        return {
            "status": "conflicting_constraints",
            "conflicts": conflicts,
            "suggestion": "请修改上述约束条件后重新规划。"
            if conflicts
            else "未检测到明显冲突。",
            "partial_plan_attempted": len(conflicts) <= 1,
        }

    @staticmethod
    def when_no_hotel_available(
        city: str, prefs: dict[str, Any]
    ) -> dict[str, Any]:
        """场景：找不到符合条件的酒店（星级/价格不满足）。"""
        return {
            "status": "hotel_not_found",
            "city": city,
            "suggestion": f"在{city}未找到符合条件的酒店。"
                          f"建议：1) 降低星级要求；2) 提高预算上限；3) 考虑周边城市。",
            "fallback_action": "relax_constraints",
            "relaxed_params": {
                "star": max((prefs.get("hotel_star", 3) - 1), 1),
            },
        }

    @staticmethod
    def when_no_attraction_found(
        city: str, prefs: dict[str, Any]
    ) -> dict[str, Any]:
        """场景：找不到景点信息。"""
        return {
            "status": "attraction_not_found",
            "city": city,
            "suggestion": f"在{city}暂未找到景点信息。"
                          f"建议查看当地旅游官方网站获取最新景点推荐。",
        }
