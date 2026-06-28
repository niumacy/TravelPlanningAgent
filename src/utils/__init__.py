"""令牌桶限流器：控制 API 调用频率，避免触发限流（429 错误）。"""

from __future__ import annotations

import time
import threading
from typing import Callable, Any

from src.config import RATE_LIMIT_CONFIGS


class TokenBucket:
    """
    令牌桶限流器。

    算法：
    - 以固定速率向桶中添加令牌
    - 每次 API 调用消耗一个令牌
    - 桶空时等待，有令牌时立即执行

    Args:
        rate: 每秒添加的令牌数（决定最大 QPS）
        burst: 桶容量（允许的突发大小）
    """

    def __init__(self, rate: float, burst: float):
        self.rate = rate
        self.burst = burst
        self._tokens = float(burst)
        self._last_update = time.time()
        self._lock = threading.Lock()

    def _refill(self) -> None:
        """基于时间流逝补充令牌。"""
        now = time.time()
        elapsed = now - self._last_update
        self._tokens = min(self.burst, self._tokens + elapsed * self.rate)
        self._last_update = now

    def acquire(self, tokens: float = 1.0, blocking: bool = True, timeout: float = None) -> bool:
        """
        获取令牌。

        Args:
            tokens: 需要获取的令牌数
            blocking: 是否阻塞等待
            timeout: 最大等待时间（秒），None 表示无限等待

        Returns:
            True: 获取成功
            False: 超时放弃
        """
        deadline = time.time() + timeout if timeout else float("inf")

        while True:
            with self._lock:
                self._refill()
                if self._tokens >= tokens:
                    self._tokens -= tokens
                    return True

            if not blocking or time.time() >= deadline:
                return False

            sleep_time = (tokens - (self._tokens if hasattr(self, "_tokens") else 0)) / self.rate
            sleep_time = min(max(sleep_time, 0.05), deadline - time.time())
            if sleep_time > 0:
                time.sleep(sleep_time)


class RateLimiter:
    """
    限流器封装：针对不同模型自动配置限流参数。

    用法：
        limiter = RateLimiter(model="deepseek-chat")
        with limiter:
            response = client.chat.completions.create(...)
    """

    DEFAULT_CONFIGS: dict[str, dict[str, float]] = {
        "deepseek-chat": {"rate": 10, "burst": 15},
        "deepseek-reasoner": {"rate": 5, "burst": 8},
        "gpt-4o": {"rate": 10, "burst": 15},
        "gpt-4o-mini": {"rate": 20, "burst": 30},
    }

    def __init__(self, model: str = "deepseek-chat"):
        config = RATE_LIMIT_CONFIGS.get(model) or self.DEFAULT_CONFIGS.get(model, {"rate": 5, "burst": 10})
        self.bucket = TokenBucket(rate=config["rate"], burst=config["burst"])
        self.model = model

    def __enter__(self) -> "RateLimiter":
        self.bucket.acquire(tokens=1.0, blocking=True, timeout=120.0)
        return self

    def __exit__(self, *args) -> None:
        pass

    @staticmethod
    def call_with_retry(
        func: Callable[..., Any],
        model: str = "deepseek-chat",
        max_retries: int = 5,
        **kwargs,
    ) -> Any:
        """
        带限流和重试的 API 调用封装。

        策略：
        1. 限流器控制 QPS
        2. 遇到 429 → 等待 Retry-After 后重试（最多 max_retries 次）
        3. 每次重试之间有指数退避
        """
        limiter = RateLimiter(model=model)

        for attempt in range(max_retries):
            try:
                with limiter:
                    return func(**kwargs)
            except Exception as e:
                err_str = str(e)
                if "429" in err_str or "rate limit" in err_str.lower() or "RateLimitError" in type(e).__name__:
                    retry_after = 2 ** attempt
                    print(f"[限流] 触发限流，等待 {retry_after}s（第{attempt+1}次重试）...")
                    time.sleep(retry_after)
                elif attempt < max_retries - 1:
                    wait = 2 ** attempt
                    print(f"[错误] {e}，{wait}s 后重试...")
                    time.sleep(wait)
                else:
                    raise
