"""预算管理 Agent：负责全局预算分配、支出记录与超支预警。"""

from __future__ import annotations

import logging
from typing import Any, Optional

from src.config import BUDGET_WEIGHTS

logger = logging.getLogger(__name__)


class BudgetAgent:
    """
    预算管理 Agent，负责全局预算分配与监控。

    核心能力：
    1. 智能分配预算（按类别比例分配）
    2. 支出检查（每次选择前判断是否超出）
    3. 实际支出记录
    4. 生成预算使用报告
    """

    def __init__(
        self,
        total_budget: float,
        weights: Optional[dict[str, float]] = None,
        mode: str = "strict",  # "strict" 或 "warn"
    ):
        """
        Args:
            total_budget: 总预算（元）
            weights: 各类别预算权重，默认使用 config.py 中的配置
            mode: "strict" 严格模式（超支时禁止选择）/ "warn" 警告模式（仅提示）
        """
        if total_budget < 0:
            raise ValueError(f"预算不能为负数: {total_budget}")

        self.total_budget = total_budget
        self.mode = mode
        self.weights = weights or BUDGET_WEIGHTS

        # 分配与支出记录
        self.allocated: dict[str, float] = {}
        self.spent: dict[str, float] = {}
        self.warnings: list[str] = []

    def allocate(self) -> dict[str, float]:
        """
        智能分配预算（按类别比例）。

        默认比例：
        - 航班: 35%
        - 酒店: 30%
        - 餐饮: 15%
        - 景点: 10%
        - 市内交通: 10%

        Returns:
            各类别分配预算字典
        """
        if abs(sum(self.weights.values()) - 1.0) > 0.01:
            logger.warning(
                f"预算权重之和不等于 1: {self.weights}，"
                f"将归一化处理"
            )
            total_w = sum(self.weights.values())
            self.weights = {k: v / total_w for k, v in self.weights.items()}

        self.allocated = {
            category: self.total_budget * weight
            for category, weight in self.weights.items()
        }

        items = []
        for k, v in self.allocated.items():
            w = self.weights.get(k, 0)
            items.append(f"{k}: {v:.0f}元({w * 100:.0f}%)")
        logger.info("预算分配完成: 总计 %.0f元 [%s]", self.total_budget, ", ".join(items))
        return self.allocated

    def check(self, category: str, amount: float) -> bool:
        """
        检查某项支出是否超出分配预算。

        Args:
            category: 支出类别（如 "hotel", "flight"）
            amount: 支出金额

        Returns:
            True: 可以支出（在预算内）
            False: 超预算
        """
        category_allocated = self.allocated.get(category, 0.0)
        category_spent = self.spent.get(category, 0.0)

        if category_spent + amount > category_allocated:
            self.warnings.append(
                f"类别 [{category}] 即将/已超支："
                f"已花费 {category_spent:.0f}元 + 新增 {amount:.0f}元 "
                f"> 分配 {category_allocated:.0f}元"
            )
            logger.warning(f"[BudgetAgent] 超支警告: {self.warnings[-1]}")
            return False

        return True

    def record(self, category: str, amount: float) -> None:
        """
        记录实际支出。

        Args:
            category: 支出类别
            amount: 支出金额
        """
        if amount < 0:
            logger.warning(f"[BudgetAgent] 收到负数支出: {category}={amount}，忽略")
            return

        self.spent[category] = self.spent.get(category, 0.0) + amount
        logger.debug(
            f"[BudgetAgent] 记录支出: {category} += {amount:.0f}元 "
            f"(累计: {self.spent[category]:.0f}元)"
        )

    def get_remaining(self, category: str) -> float:
        """获取某类别的剩余预算。"""
        allocated = self.allocated.get(category, 0.0)
        spent = self.spent.get(category, 0.0)
        return max(allocated - spent, 0.0)

    def can_afford(self, amount: float) -> bool:
        """检查总预算是否足够支付指定金额。"""
        total_spent = sum(self.spent.values())
        return (total_spent + amount) <= self.total_budget

    def summary(self) -> dict[str, Any]:
        """
        生成预算使用报告。

        Returns:
            包含总计、分类明细、利用率的完整报告
        """
        total_spent = sum(self.spent.values())
        remaining = max(self.total_budget - total_spent, 0.0)
        utilization = (
            (total_spent / self.total_budget * 100)
            if self.total_budget > 0
            else 0.0
        )

        category_details = {}
        for category in set(list(self.allocated.keys()) + list(self.spent.keys())):
            cat_allocated = self.allocated.get(category, 0.0)
            cat_spent = self.spent.get(category, 0.0)
            cat_remaining = max(cat_allocated - cat_spent, 0.0)
            cat_util = (
                (cat_spent / cat_allocated * 100)
                if cat_allocated > 0
                else 0.0
            )
            category_details[category] = {
                "allocated": round(cat_allocated, 2),
                "spent": round(cat_spent, 2),
                "remaining": round(cat_remaining, 2),
                "utilization_pct": round(cat_util, 1),
                "over_budget": cat_spent > cat_allocated if cat_allocated > 0 else False,
            }

        return {
            "total_budget": round(self.total_budget, 2),
            "total_spent": round(total_spent, 2),
            "remaining": round(remaining, 2),
            "utilization_rate": round(utilization / 100, 4),
            "utilization_pct": round(utilization, 1),
            "by_category": self.spent.copy(),
            "category_details": category_details,
            "warnings": self.warnings.copy(),
            "is_over_budget": total_spent > self.total_budget,
        }

    def reset(self) -> None:
        """重置所有记录（用于重新规划时）。"""
        self.spent = {}
        self.warnings = []
        self.allocate()

    def get_overspent_categories(self) -> list[str]:
        """获取超支的类别列表。"""
        overspent = []
        for category in self.allocated:
            cat_allocated = self.allocated[category]
            cat_spent = self.spent.get(category, 0.0)
            if cat_spent > cat_allocated and cat_allocated > 0:
                overspent.append(
                    f"{category} (已花 {cat_spent:.0f}元 / 分配 {cat_allocated:.0f}元)"
                )
        return overspent
