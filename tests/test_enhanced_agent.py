"""EnhancedTravelAgent 单元测试。"""

import pytest
import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.enhanced_agent import EnhancedTravelAgent
from src.budget_agent import BudgetAgent


class MockLLM:
    """模拟 LLM for EnhancedAgent 测试"""

    def __init__(self, response_override: str = ""):
        self.response_override = response_override
        self.call_count = 0

    def chat(self, messages, **kwargs):
        self.call_count += 1
        if self.response_override:
            return self.response_override

        last_msg = messages[-1]["content"] if messages else ""
        content = last_msg.lower()

        if "finish" in content or self.call_count > 8:
            return json.dumps({"thought": "规划完成", "action_type": "FINISH", "action_params": {}})
        elif "query_flights" in content:
            return json.dumps({"thought": "查询航班", "action_type": "query_flights", "action_params": {}})
        elif "query_hotels" in content:
            return json.dumps({"thought": "查询酒店", "action_type": "query_hotels", "action_params": {}})
        elif "restaurant" in content or "餐厅" in content:
            return json.dumps({"thought": "查询餐厅", "action_type": "query_restaurants", "action_params": {}})
        elif "景点" in content or "attraction" in content:
            return json.dumps({"thought": "推荐景点", "action_type": "recommend_attractions", "action_params": {}})
        else:
            return json.dumps({"thought": "继续规划", "action_type": "FINISH", "action_params": {}})


class MockTool:
    def __init__(self, results=None):
        self.results = results or []

    def __call__(self, *args, **kwargs):
        return self.results


class MockEmptyTool:
    def __call__(self, *args, **kwargs):
        return []


class TestEnhancedTravelAgent:

    def test_plan_basic(self):
        """测试基本规划流程（使用 Mock）"""
        agent = EnhancedTravelAgent(llm_model=MockLLM())

        # 通过 monkeypatch 替换工具注册表中的函数
        agent.tool_registry["query_flights"] = MockEmptyTool()
        agent.tool_registry["query_trains"] = MockEmptyTool()
        agent.tool_registry["query_hotels"] = MockEmptyTool()
        agent.tool_registry["query_restaurants"] = MockEmptyTool()
        agent.tool_registry["recommend_attractions"] = MockTool([{
            "attraction_id": "ATTR_001",
            "name": "测试景点",
            "rating": 4.5,
            "ticket_price": 50,
        }])

        result = agent.plan("去上海3天，预算5000元")

        assert "itinerary" in result
        assert "budget_summary" in result
        assert "constraint_check" in result
        assert len(result["itinerary"]) == 3

    def test_plan_with_budget(self):
        """测试预算分配：验证分配逻辑本身（不依赖真实 LLM 偏好提取）。"""
        agent = EnhancedTravelAgent(llm_model=MockLLM())
        agent.tool_registry["query_flights"] = MockEmptyTool()
        agent.tool_registry["query_trains"] = MockEmptyTool()
        agent.tool_registry["query_hotels"] = MockEmptyTool()
        agent.tool_registry["query_restaurants"] = MockEmptyTool()
        agent.tool_registry["recommend_attractions"] = MockTool([])

        # 直接调用 plan，跳过 preference_agent（用规则提取）
        result = agent.plan("去杭州2天")

        budget = result["budget_summary"]
        # 规则提取无法识别杭州，默认预算5000（DEFAULT_BUDGET）
        # 测试的是分配逻辑是否正确按比例执行
        assert budget["total_budget"] == 5000.0
        # 验证分配比例（5000 * 0.35 = 1750）
        cat_details = budget.get("category_details", {})
        assert abs(cat_details["flight"]["allocated"] - 1750.0) < 0.1

    def test_constraint_verification(self):
        """测试约束验证"""
        agent = EnhancedTravelAgent(llm_model=MockLLM())

        itinerary = [{
            "day": 1,
            "date": "2026-07-01",
            "hotel": {"star": 5, "price": 800},
            "meals": {"breakfast": {}, "lunch": {}, "dinner": {}},
        }]
        prefs = {"hotel_star": 3, "dietary_restrictions": [], "duration": 1}
        budget = BudgetAgent(total_budget=1000)
        budget.allocate()
        budget.spent = {"hotel": 800, "flight": 350}

        checks = agent._verify_constraints(itinerary, prefs, budget)
        assert checks["hotel_star_ok"] is True
        assert checks["budget_ok"] is False

    def test_plan_zero_budget(self):
        """测试零预算时的默认值处理"""
        agent = EnhancedTravelAgent(llm_model=MockLLM())
        agent.tool_registry["query_flights"] = MockEmptyTool()
        agent.tool_registry["query_trains"] = MockEmptyTool()
        agent.tool_registry["query_hotels"] = MockEmptyTool()
        agent.tool_registry["query_restaurants"] = MockEmptyTool()
        agent.tool_registry["recommend_attractions"] = MockTool([])

        result = agent.plan("去北京")  # 没有预算

        assert result["budget_summary"]["total_budget"] == 5000.0  # 使用默认值

    def test_adapt_plan(self):
        """测试动态调整功能"""
        agent = EnhancedTravelAgent(llm_model=MockLLM())
        current_plan = {
            "itinerary": [
                {"day": 1, "date": "2026-07-01", "status": "planned", "spent": {}},
                {"day": 2, "date": "2026-07-02", "status": "planned", "spent": {}},
            ],
            "budget_summary": {"total_budget": 5000, "total_spent": 1000},
            "total_cost": 1000,
            "constraint_check": {},
            "preferences": {"destination": "云南", "duration": 2},
        }

        result = agent.adjust_plan(current_plan, "第2天改去杭州")

        assert "itinerary" in result
        assert "modification_summary" in result
