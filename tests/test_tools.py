"""工具封装层单元测试。"""

import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.tools.flight_tool import query_flights
from src.tools.hotel_tool import query_hotels
from src.tools.restaurant_tool import query_restaurants
from src.tools.attraction_tool import recommend_attractions, get_attraction_details
from src.tools.train_tool import query_trains
from src.tools.base_tool import safe_tool_call, with_retry, format_tool_result


class TestFlightTool:
    def test_query_flights_returns_list(self):
        results = query_flights(origin="北京", destination="上海", date="2026-07-01")
        assert isinstance(results, list)

    def test_query_flights_sorted_by_price(self):
        results = query_flights(origin="北京", destination="上海", date="2026-07-01")
        if len(results) > 1:
            prices = [r.get("price", float("inf")) for r in results]
            assert prices == sorted(prices)


class TestHotelTool:
    def test_query_hotels_returns_list(self):
        results = query_hotels(city="昆明")
        assert isinstance(results, list)

    def test_query_hotels_by_star(self):
        results = query_hotels(city="北京", star=4)
        # 所有返回酒店的星级应该 >= 4（因为 mock 数据会过滤）
        for r in results:
            assert r.get("star", 0) >= 4


class TestRestaurantTool:
    def test_query_restaurants_returns_list(self):
        results = query_restaurants(city="成都")
        assert isinstance(results, list)

    def test_query_restaurants_sorted_by_rating(self):
        results = query_restaurants(city="成都")
        if len(results) > 1:
            ratings = [r.get("rating", 0) for r in results]
            assert ratings == sorted(ratings, reverse=True)


class TestAttractionTool:
    def test_recommend_attractions_returns_list(self):
        results = recommend_attractions(city="北京")
        assert isinstance(results, list)
        assert len(results) > 0

    def test_get_attraction_details(self):
        details = get_attraction_details("ATTR_北京_故宫")
        assert isinstance(details, dict)
        assert "attraction_id" in details


class TestTrainTool:
    def test_query_trains_returns_list(self):
        results = query_trains(origin="北京", destination="上海", date="2026-07-01")
        assert isinstance(results, list)


class TestBaseTool:
    def test_safe_tool_call_success(self):
        result = safe_tool_call(query_flights, [], origin="北京", destination="上海", date="2026-07-01")
        assert isinstance(result, list)

    def test_safe_tool_call_failure_default(self):
        def failing_func():
            raise RuntimeError("模拟失败")

        result = safe_tool_call(failing_func, default="fallback_value")
        assert result == "fallback_value"

    def test_format_tool_result_list(self):
        result = format_tool_result([1, 2, 3])
        assert "列表" in result or "空" in result or "3" in result

    def test_format_tool_result_none(self):
        result = format_tool_result(None)
        assert "空" in result or "None" in result
