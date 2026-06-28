"""TravelAgent 工具封装层统一导出。"""

from src.tools.base_tool import (
    with_retry,
    safe_tool_call,
    format_tool_result,
    ToolExecutionError,
)
from src.tools.flight_tool import query_flights
from src.tools.hotel_tool import query_hotels
from src.tools.restaurant_tool import query_restaurants
from src.tools.attraction_tool import (
    recommend_attractions,
    query_attraction_details,
    get_attraction_details,
)
from src.tools.train_tool import query_trains
from src.tools.location_tool import location_search

__all__ = [
    # 基类
    "with_retry",
    "safe_tool_call",
    "format_tool_result",
    "ToolExecutionError",
    # 工具
    "query_flights",
    "query_hotels",
    "query_restaurants",
    "recommend_attractions",
    "query_attraction_details",
    "get_attraction_details",
    "query_trains",
    "location_search",
]
