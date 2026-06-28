"""Token 使用量追踪器：实时监控每日消耗，避免超出免费额度。"""

from __future__ import annotations

from datetime import datetime
from collections import defaultdict


class UsageTracker:
    """Token 使用量追踪器"""

    def __init__(self, daily_limit: int = 1_000_000):
        self.daily_limit = daily_limit
        self.usage_log: dict[str, int] = defaultdict(int)
        self.call_log: dict[str, int] = defaultdict(int)

    def record(self, prompt_tokens: int, completion_tokens: int) -> None:
        """记录一次 API 调用的 Token 消耗。"""
        today = datetime.now().strftime("%Y-%m-%d")
        self.usage_log[today] += prompt_tokens + completion_tokens
        self.call_log[today] += 1

    def get_remaining(self) -> dict:
        """获取今日剩余额度。"""
        today = datetime.now().strftime("%Y-%m-%d")
        used = self.usage_log.get(today, 0)
        remaining = max(self.daily_limit - used, 0)
        return {
            "date": today,
            "used": used,
            "remaining": remaining,
            "limit": self.daily_limit,
            "utilization": used / self.daily_limit if self.daily_limit else 0,
            "calls_today": self.call_log.get(today, 0),
        }

    def check_quota(self, estimated_tokens: int = 500) -> bool:
        """
        检查是否还有足够配额执行下一个请求。
        预留 10% 余量作为安全边界。
        """
        info = self.get_remaining()
        safety_margin = self.daily_limit * 0.10
        return info["remaining"] > (estimated_tokens + safety_margin)

    def get_cost_estimate(self, model: str = "deepseek-chat") -> dict:
        """估算 API 调用成本（基于 DeepSeek 公开定价）。"""
        today = datetime.now().strftime("%Y-%m-%d")
        used = self.usage_log.get(today, 0)

        # DeepSeek-V3 定价（参考价，可能变动）
        price_per_million = {
            "deepseek-chat": 0.27,      # $0.27/M input, 暂按此估算
            "deepseek-reasoner": 0.55,  # R1 较贵
        }
        rate = price_per_million.get(model, 0.5)
        estimated_cost = (used / 1_000_000) * rate

        return {
            "model": model,
            "tokens_used": used,
            "estimated_cost_usd": round(estimated_cost, 4),
            "date": today,
        }
