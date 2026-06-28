"""BudgetAgent 单元测试。"""

import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.budget_agent import BudgetAgent


class TestBudgetAgent:
    """BudgetAgent 单元测试套件"""

    def test_allocate_default(self):
        """测试默认预算分配比例"""
        budget = BudgetAgent(total_budget=1000)
        allocated = budget.allocate()

        assert allocated["flight"] == 350.0
        assert allocated["hotel"] == 300.0
        assert allocated["food"] == 150.0
        assert allocated["attraction"] == 100.0
        assert allocated["local_transport"] == 100.0
        assert sum(allocated.values()) == 1000.0

    def test_allocate_custom_total(self):
        """测试自定义总预算的分配"""
        budget = BudgetAgent(total_budget=5000)
        allocated = budget.allocate()

        assert allocated["flight"] == 1750.0
        assert allocated["hotel"] == 1500.0
        assert sum(allocated.values()) == 5000.0

    def test_check_within_budget(self):
        """测试在预算范围内的支出检查"""
        budget = BudgetAgent(total_budget=1000)
        budget.allocate()

        assert budget.check("flight", 300) is True
        assert budget.check("hotel", 200) is True

    def test_check_exceeds_budget(self):
        """测试超出预算的支出检查"""
        budget = BudgetAgent(total_budget=1000)
        budget.allocate()

        assert budget.check("flight", 400) is False  # 分配350，超出

    def test_record_and_summary(self):
        """测试支出记录和汇总"""
        budget = BudgetAgent(total_budget=1000)
        budget.allocate()

        budget.record("flight", 300)
        budget.record("hotel", 200)
        budget.record("flight", 50)

        summary = budget.summary()
        assert summary["total_spent"] == 550.0
        assert summary["by_category"]["flight"] == 350.0
        assert summary["by_category"]["hotel"] == 200.0
        assert summary["remaining"] == 450.0
        assert abs(summary["utilization_rate"] - 0.55) < 0.01

    def test_zero_budget(self):
        """测试零预算场景"""
        budget = BudgetAgent(total_budget=0)
        budget.allocate()
        summary = budget.summary()
        assert summary["total_spent"] == 0
        assert summary["utilization_rate"] == 0

    def test_negative_budget_raises(self):
        """测试负预算抛出异常"""
        with pytest.raises(ValueError, match="预算不能为负数"):
            BudgetAgent(total_budget=-100)

    def test_get_remaining(self):
        """测试剩余预算查询"""
        budget = BudgetAgent(total_budget=1000)
        budget.allocate()
        budget.record("flight", 200)

        assert budget.get_remaining("flight") == 150.0
        assert budget.get_remaining("hotel") == 300.0

    def test_can_afford(self):
        """测试能否支付"""
        budget = BudgetAgent(total_budget=1000)
        budget.allocate()

        assert budget.can_afford(500) is True
        assert budget.can_afford(1500) is False

    def test_reset(self):
        """测试重置"""
        budget = BudgetAgent(total_budget=1000)
        budget.allocate()
        budget.record("flight", 200)

        budget.reset()
        summary = budget.summary()
        assert summary["total_spent"] == 0
        assert budget.spent == {}
