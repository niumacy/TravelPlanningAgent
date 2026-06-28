"""汇率服务（v4 新增）。

策略：
- 内置常用货币汇率（基准: 1 CNY = X 外币）
- 标注『参考汇率 · 实际以支付时为准』
- 永远不抛异常

真实生产应该接实时 API（如 exchangerate-api.com 免费 1500 次/月），
本项目为离线友好先内置，定期人工更新。
"""

from __future__ import annotations

from datetime import datetime
from typing import Any


# ── 内置汇率（基准日 2024-Q4 近似值） ───────────────────────────────
# 1 CNY = X [currency]
RATES_FROM_CNY: dict[str, float] = {
    "CNY": 1.0,
    "USD": 0.139,    # 1 CNY ≈ 0.139 USD
    "EUR": 0.130,    # 1 CNY ≈ 0.130 EUR
    "JPY": 21.5,     # 1 CNY ≈ 21.5 JPY
    "GBP": 0.110,
    "KRW": 192.0,
    "THB": 4.85,
    "SGD": 0.189,
    "HKD": 1.085,
    "TWD": 4.45,
    "AUD": 0.215,
    "CAD": 0.193,
    "CHF": 0.126,
    "RUB": 13.5,
    "INR": 11.7,
    "IDR": 2220.0,
    "MYR": 0.625,
    "VND": 3490.0,
    "NZD": 0.235,
}

# 元数据
META: dict[str, dict[str, str]] = {
    "CNY": {"name": "人民币", "icon": "🇨🇳", "symbol": "¥"},
    "USD": {"name": "美元",   "icon": "🇺🇸", "symbol": "$"},
    "EUR": {"name": "欧元",   "icon": "🇪🇺", "symbol": "€"},
    "JPY": {"name": "日元",   "icon": "🇯🇵", "symbol": "¥"},
    "GBP": {"name": "英镑",   "icon": "🇬🇧", "symbol": "£"},
    "KRW": {"name": "韩元",   "icon": "🇰🇷", "symbol": "₩"},
    "THB": {"name": "泰铢",   "icon": "🇹🇭", "symbol": "฿"},
    "SGD": {"name": "新加坡元", "icon": "🇸🇬", "symbol": "S$"},
    "HKD": {"name": "港币",   "icon": "🇭🇰", "symbol": "HK$"},
    "TWD": {"name": "新台币", "icon": "🇹🇼", "symbol": "NT$"},
    "AUD": {"name": "澳元",   "icon": "🇦🇺", "symbol": "A$"},
    "CAD": {"name": "加元",   "icon": "🇨🇦", "symbol": "C$"},
    "CHF": {"name": "瑞士法郎", "icon": "🇨🇭", "symbol": "CHF"},
}


def convert(amount_cny: float, target_currency: str) -> float | None:
    """把人民币金额换算成目标币种。失败返回 None。"""
    if target_currency not in RATES_FROM_CNY:
        return None
    return amount_cny * RATES_FROM_CNY[target_currency]


def format_money(amount: float | int | None, currency: str) -> str:
    """格式化货币（无单位换算，假设 amount 已是目标币种）。"""
    if amount is None or amount == 0:
        return "—"
    meta = META.get(currency, {"symbol": currency, "icon": ""})
    symbol = meta["symbol"]
    currency_name = meta.get("name", currency)
    # 日元/韩元/越南盾/印尼盾/卢布 通常无小数
    if currency in ("JPY", "KRW", "IDR", "VND", "RUB"):
        return f"{symbol}{float(amount):,.0f}"
    return f"{symbol}{float(amount):,.2f}"


def get_currency_meta(currency: str) -> dict[str, str]:
    return META.get(currency, {"name": currency, "icon": "", "symbol": currency})


def list_supported() -> list[str]:
    return list(RATES_FROM_CNY.keys())


def get_summary() -> dict[str, Any]:
    """汇率表元信息。"""
    return {
        "base": "CNY",
        "supported": list_supported(),
        "last_updated": "2024-Q4 (参考)",
        "note": "汇率仅供参考，实际以支付时为准",
    }