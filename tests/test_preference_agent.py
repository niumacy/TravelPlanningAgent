"""PreferenceAgent 单元测试。"""

import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.preference_agent import PreferenceAgent


class MockLLM:
    """模拟 LLM（用于测试，不调用真实 API）"""

    def __init__(self, response_text: str):
        self.response_text = response_text

    def chat(self, messages, **kwargs):
        return type("Response", (), {"content": self.response_text})()


class TestPreferenceAgent:
    """PreferenceAgent 单元测试套件"""

    def test_extract_complete_request(self):
        """测试完整需求文本的提取"""
        mock_response = (
            '{"destination":"云南","origin":"北京","duration":5,'
            '"total_budget":8000,"date":"2026-07-15",'
            '"hotel_star":4,"dietary_restrictions":["辣"],'
            '"transport_preference":"flight","travel_style":"normal"}'
        )

        agent = PreferenceAgent(llm_model=MockLLM(mock_response))
        prefs = agent.extract(
            "我想7月15日去云南玩5天，从北京出发，总预算8000元，"
            "不住太差的酒店，不吃辣，倾向于坐飞机"
        )

        assert prefs["destination"] == "云南"
        assert prefs["origin"] == "北京"
        assert prefs["duration"] == 5
        assert prefs["total_budget"] == 8000.0
        assert "辣" in prefs["dietary_restrictions"]
        assert prefs["hotel_star"] == 4
        assert prefs["transport_preference"] == "flight"

    def test_extract_partial_request(self):
        """测试部分信息缺失时的默认值"""
        mock_response = '{"destination":"上海","duration":3,"total_budget":3000}'

        agent = PreferenceAgent(llm_model=MockLLM(mock_response))
        prefs = agent.extract("去上海3天，预算3000")

        assert prefs["destination"] == "上海"
        assert prefs["duration"] == 3
        # 缺失字段应有默认值
        assert prefs["hotel_star"] == 3
        assert prefs["transport_preference"] == "any"
        assert prefs["travel_style"] == "normal"

    def test_extract_dietary_restrictions(self):
        """测试饮食禁忌提取"""
        mock_response = (
            '{"destination":"成都","duration":4,"total_budget":5000,'
            '"dietary_restrictions":["辣","花椒"]}'
        )

        agent = PreferenceAgent(llm_model=MockLLM(mock_response))
        prefs = agent.extract("去成都4天，预算5000，不能吃辣和花椒")

        assert "辣" in prefs["dietary_restrictions"]
        assert "花椒" in prefs["dietary_restrictions"]

    def test_llm_failure_fallback(self):
        """测试 LLM 提取失败时 fallback 到规则提取"""
        agent = PreferenceAgent(llm_model=MockLLM("这不是有效的JSON响应"))

        prefs = agent.extract("去北京3天预算2000元")
        # 应该 fallback 到规则提取而非崩溃
        assert prefs is not None
        assert "destination" in prefs

    def test_empty_input(self):
        """测试空输入返回默认值"""
        agent = PreferenceAgent(llm_model=MockLLM(""))
        prefs = agent.extract("")

        assert prefs["destination"] == "待定"
        assert prefs["duration"] == 3

    def test_rules_extraction(self):
        """测试规则提取模式（不使用 LLM）"""
        agent = PreferenceAgent(llm_model=MockLLM(""))
        prefs = agent.extract(
            "5天时间去云南，预算8000元，住4星以上酒店，不吃辣",
            use_llm=False,
        )

        assert prefs["destination"] == "云南"
        assert prefs["duration"] == 5
        assert prefs["total_budget"] == 8000.0
        assert prefs["hotel_star"] == 4
        assert "辣" in prefs["dietary_restrictions"]

    def test_hotel_star_bounds(self):
        """测试酒店星级边界值"""
        mock_response = '{"destination":"杭州","duration":3,"total_budget":5000,"hotel_star":10}'
        agent = PreferenceAgent(llm_model=MockLLM(mock_response))
        prefs = agent.extract("去杭州3天预算5000要住10星酒店")

        # 应被限制在 1-5 范围内
        assert prefs["hotel_star"] == 5

    def test_negative_budget_handled(self):
        """测试负数预算处理"""
        mock_response = '{"destination":"成都","duration":3,"total_budget":-500}'
        agent = PreferenceAgent(llm_model=MockLLM(mock_response))
        prefs = agent.extract("去成都3天预算负500")

        # 应被修正为0
        assert prefs["total_budget"] == 0.0
