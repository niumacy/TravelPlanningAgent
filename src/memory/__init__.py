"""用户画像管理：维护用户偏好、预算、历史行程等跨会话记忆。"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field, asdict
from typing import Optional, Any

logger = logging.getLogger(__name__)


@dataclass
class UserProfile:
    """用户画像数据结构"""

    user_id: str
    name: str = ""

    # 偏好
    preferred_cities: list[str] = field(default_factory=list)
    preferred_hotel_star: int = 3
    budget_per_day: float = 500.0
    dietary_restrictions: list[str] = field(default_factory=list)
    travel_style: str = "normal"  # "budget" / "normal" / "luxury"
    preferred_transport: str = "any"  # "flight" / "train" / "any"

    # 记忆
    past_trips: list[dict[str, Any]] = field(default_factory=list)
    total_trip_count: int = 0

    # 扩展字段
    extra: dict[str, Any] = field(default_factory=dict)

    def update_from_trip(self, trip_plan: dict[str, Any]) -> None:
        """从一次行程中学习，更新用户画像。"""
        self.total_trip_count += 1

        trip_record = {
            "destination": trip_plan.get("destination", ""),
            "duration": trip_plan.get("duration", 0),
            "total_budget": trip_plan.get("total_budget", 0),
            "actual_cost": trip_plan.get("total_cost", 0),
            "style": trip_plan.get("travel_style", "normal"),
        }
        self.past_trips.append(trip_record)

        # 从行程中提取偏好（简单规则）
        itinerary = trip_plan.get("itinerary", [])
        hotel_stars = [
            day.get("hotel", {}).get("star", 0)
            for day in itinerary
            if day.get("hotel")
        ]
        if hotel_stars:
            avg_star = sum(hotel_stars) / len(hotel_stars)
            if avg_star > self.preferred_hotel_star:
                self.preferred_hotel_star = int(round(avg_star))

    def update_from_conversation(self, text: str) -> bool:
        """
        从对话内容中提取偏好更新（简化版）。
        实际使用时可结合 PreferenceAgent 的 LLM 提取能力。

        Returns:
            True: 有更新，False: 无变化
        """
        text_lower = text.lower()
        original = asdict(self)
        changed = False

        if "不住" in text or "不低于" in text:
            if "五星" in text or "5星" in text:
                self.preferred_hotel_star = 5
                changed = True
            elif "四星" in text or "4星" in text:
                self.preferred_hotel_star = 4
                changed = True

        if "豪华" in text or "奢华" in text:
            self.travel_style = "luxury"
            changed = True
        elif "经济" in text or "省钱" in text or "穷游" in text:
            self.travel_style = "budget"
            changed = True

        if "火车" in text or "高铁" in text:
            self.preferred_transport = "train"
            changed = True
        elif "飞机" in text:
            self.preferred_transport = "flight"
            changed = True

        if changed:
            logger.info(f"用户画像已更新: {self.user_id}")

        return changed

    def to_constraint_dict(self) -> dict[str, Any]:
        """转换为约束字典，传递给 Agent。"""
        return {
            "hotel_star": self.preferred_hotel_star,
            "budget_per_day": self.budget_per_day,
            "dietary_restrictions": self.dietary_restrictions,
            "transport_preference": self.preferred_transport,
            "travel_style": self.travel_style,
            "preferred_cities": self.preferred_cities,
        }

    def to_dict(self) -> dict[str, Any]:
        """导出为字典（支持 JSON 序列化）。"""
        return asdict(self)

    def save(self, filepath: str) -> None:
        """保存到文件。"""
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, ensure_ascii=False, indent=2)
        logger.info(f"用户画像已保存: {filepath}")

    @classmethod
    def load(cls, filepath: str) -> "UserProfile":
        """从文件加载。"""
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        return cls(**data)

    def __repr__(self) -> str:
        return (
            f"UserProfile(id={self.user_id}, name={self.name}, "
            f"style={self.travel_style}, star={self.preferred_hotel_star}, "
            f"dietary={self.dietary_restrictions})"
        )


class ProfileManager:
    """用户画像管理器：管理多个用户，支持持久化。"""

    def __init__(self, storage_dir: str = "data/profiles"):
        import os
        self.storage_dir = storage_dir
        os.makedirs(storage_dir, exist_ok=True)
        self._cache: dict[str, UserProfile] = {}

    def get_profile(self, user_id: str) -> UserProfile:
        """获取用户画像（从缓存或文件）。"""
        if user_id in self._cache:
            return self._cache[user_id]

        filepath = f"{self.storage_dir}/{user_id}.json"
        if os.path.exists(filepath):
            profile = UserProfile.load(filepath)
        else:
            profile = UserProfile(user_id=user_id)

        self._cache[user_id] = profile
        return profile

    def save_profile(self, profile: UserProfile) -> None:
        """保存用户画像到文件。"""
        filepath = f"{self.storage_dir}/{profile.user_id}.json"
        profile.save(filepath)
        self._cache[profile.user_id] = profile

    def update_profile(self, user_id: str, trip_plan: dict[str, Any]) -> None:
        """从一次行程更新用户画像。"""
        profile = self.get_profile(user_id)
        profile.update_from_trip(trip_plan)
        self.save_profile(profile)
