"""工具封装基类：提供统一的错误处理、重试和日志能力。"""

from __future__ import annotations

import time
import logging
from typing import Any, Callable, TypeVar, Optional

logger = logging.getLogger(__name__)

T = TypeVar("T")


class ToolExecutionError(Exception):
    """工具执行异常"""

    def __init__(self, tool_name: str, message: str, retry_count: int = 0):
        self.tool_name = tool_name
        self.message = message
        self.retry_count = retry_count
        super().__init__(f"[{tool_name}] {message} (retry #{retry_count})")


def with_retry(
    func: Callable[..., T],
    max_retries: int = 3,
    backoff: float = 1.0,
    tool_name: Optional[str] = None,
) -> Callable[..., T]:
    """
    工具调用的重试装饰器。使用指数退避策略。

    Args:
        func: 被装饰的函数
        max_retries: 最大重试次数
        backoff: 基础退避时间（秒）
        tool_name: 工具名称（用于日志）

    Returns:
        装饰后的函数
    """

    def wrapper(*args, **kwargs) -> T:
        name = tool_name or getattr(func, "__name__", "unknown")
        last_error: Optional[Exception] = None

        for attempt in range(max_retries + 1):
            try:
                result = func(*args, **kwargs)
                # 空结果不报错，但记录警告
                if result is None or (isinstance(result, list) and len(result) == 0):
                    logger.warning(
                        f"[{name}] 返回空结果 | args={args[:2]} | "
                        f"kwargs={ {k: v for k, v in list(kwargs.items())[:3]} }"
                    )
                return result

            except Exception as e:
                last_error = e
                if attempt < max_retries:
                    wait_time = backoff * (2 ** attempt)
                    logger.warning(
                        f"[{name}] 第 {attempt + 1} 次尝试失败: {e}，"
                        f"等待 {wait_time:.1f}s 后重试..."
                    )
                    time.sleep(wait_time)
                else:
                    logger.error(f"[{name}] 全部 {max_retries + 1} 次尝试均失败: {last_error}")

        raise ToolExecutionError(
            tool_name=name,
            message=str(last_error),
            retry_count=max_retries,
        )

    return wrapper


def safe_tool_call(
    tool_func: Callable[..., T],
    default: Optional[T] = None,
    max_retries: int = 2,
    *args,
    **kwargs,
) -> Optional[T]:
    """
    安全调用工具：失败时返回默认值而不是抛出异常。

    用法：
        flights = safe_tool_call(query_flights, [], origin="北京", destination="上海")
    """
    try:
        result = tool_func(*args, **kwargs)
        return result if result is not None else default
    except Exception as e:
        logger.error(f"工具调用失败 [{tool_func.__name__}]: {e}")
        return default


def format_tool_result(result: Any, max_items: int = 5) -> str:
    """格式化工具返回结果（用于日志和观察）。"""
    if result is None:
        return "空结果 (None)"
    if not isinstance(result, (list, dict)):
        return str(result)[:200]

    if isinstance(result, list):
        if len(result) == 0:
            return "空列表 []"
        preview = result[:max_items]
        rest = len(result) - max_items
        items_str = "\n".join(f"  - {_format_item(r)}" for r in preview)
        suffix = f"\n  ... 还有 {rest} 项" if rest > 0 else ""
        return f"列表 ({len(result)} 项):\n{items_str}{suffix}"

    if isinstance(result, dict):
        return "字典: " + ", ".join(
            f"{k}={_format_item(v)}" for k, v in list(result.items())[:8]
        )

    return str(result)[:200]


def _format_item(item: Any) -> str:
    """格式化单个条目（字符串截断）。"""
    if isinstance(item, str):
        return item[:50] + ("..." if len(item) > 50 else "")
    if isinstance(item, (int, float)):
        return str(item)
    if isinstance(item, dict):
        name = item.get("name") or item.get("flight_no") or item.get("hotel_name", "")
        return str(name)[:40]
    return str(item)[:40]
