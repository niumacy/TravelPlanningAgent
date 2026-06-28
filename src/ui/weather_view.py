"""天气 + 汇率视图（v4 新增）。

三个面板：
1. 天气条：每天图标 + 温度 + 降雨概率
2. 多币种预算：CNY 默认，可切 USD/JPY/EUR
3. 雨天提示：≥2 天大雨时主动建议调整
"""

from __future__ import annotations

from typing import Any

import streamlit as st

from src.services.weather import forecast, summarize_rainy_days
from src.services.currency import (
    convert, format_money, get_currency_meta, list_supported,
)


def _weather_strip_html(forecast_list: list[dict]) -> str:
    """横向 7 天天气条。"""
    if not forecast_list:
        return ""
    days_html = ""
    for d in forecast_list:
        # 雨天加蓝色边框
        rain = d["rain_prob"]
        rain_color = "var(--primary-500)" if rain < 40 else (
            "#F59E0B" if rain < 70 else "#EF4444"
        )
        rain_warn = ""
        if rain >= 80:
            rain_warn = "🌧"
        days_html += f"""
<div class="ta-wx-day">
    <div class="ta-wx-date">{d['date'][5:]} · {['周一','周二','周三','周四','周五','周六','周日'][_wd(d['date'])]}</div>
    <div class="ta-wx-icon">{d['icon']}</div>
    <div class="ta-wx-text">{d['weather']}</div>
    <div class="ta-wx-temp">{d['temp_high']:.0f}° / {d['temp_low']:.0f}°</div>
    <div class="ta-wx-rain" style="color: {rain_color};">💧 {rain}%</div>
</div>
"""
    return f'<div class="ta-wx-strip">{days_html}</div>'


def _wd(date_str: str) -> int:
    """YYYY-MM-DD → 星期几 (0=周一)."""
    from datetime import datetime
    return datetime.strptime(date_str, "%Y-%m-%d").weekday()


def render_weather_bar(plan: dict[str, Any]) -> None:
    """渲染天气条（详情页概览下方）。"""
    city = (
        plan.get("destination")
        or plan.get("preferences", {}).get("destination", "")
    )
    if not city:
        return

    days = len(plan.get("itinerary", []))
    fc = forecast(city, days)

    if not fc:
        return

    # 雨天提示
    summary = summarize_rainy_days(fc)
    warn_html = ""
    if summary["any_heavy_rain"]:
        warn_html = f"""
<div class="ta-wx-warn">
    ⚠️ 检测到 <strong>{summary['heavy_rain_days']} 天强降雨</strong>（降雨概率≥80%），
    建议在「微调对话」中输入『雨天调整』让 Agent 增加室内景点 / 替换户外项目。
</div>
"""

    source_tag = (
        '<span style="font-size: 10px; color: var(--text-4); margin-left: 6px;">实时</span>'
        if fc[0].get("source") == "live" else
        '<span style="font-size: 10px; color: var(--text-4); margin-left: 6px;">参考</span>'
    )

    st.markdown(
        f'<div class="ta-wx-wrap">'
        f'<div class="ta-wx-header">'
        f'<span class="ta-wx-title">🌤️ {city} 天气 · {days} 天</span>'
        f'{source_tag}'
        f'<span class="ta-wx-tempavg">'
        f'平均 {summary["avg_high"]}° / {summary["avg_low"]}°'
        f'</span>'
        f'</div>'
        f'{_weather_strip_html(fc)}'
        f'{warn_html}'
        f'</div>',
        unsafe_allow_html=True,
    )


def render_currency_toggle(plan: dict[str, Any]) -> None:
    """渲染多币种预算切换（在预算仪表盘上方）。"""
    bs = plan.get("budget_summary", {})
    total_cost_cny = float(bs.get("total_spent", 0) or 0)
    if total_cost_cny <= 0:
        return

    # 简化：从预算里拿
    prefs = plan.get("preferences", {})
    base_budget = float(prefs.get("total_budget", 0) or 0)

    # 用户选择
    supported = list_supported()
    choice = st.segmented_control(
        "💱 币种",
        options=supported,
        default="CNY",
        format_func=lambda c: f"{get_currency_meta(c).get('icon', '')} {c}",
        label_visibility="collapsed",
    ) if hasattr(st, "segmented_control") else st.selectbox(
        "💱 币种", supported,
        index=0,
        format_func=lambda c: f"{get_currency_meta(c).get('icon', '')} {c}",
        label_visibility="collapsed",
    )

    if not choice:
        choice = "CNY"

    if choice == "CNY":
        return  # 默认无需显示

    cost = convert(total_cost_cny, choice)
    budget = convert(base_budget, choice) if base_budget else None
    if not cost:
        return

    text = f"≈ {format_money(cost, choice)}"
    if budget:
        text += f" / 预算 {format_money(budget, choice)}"

    st.markdown(
        f'<div class="ta-cur-banner">💱 已换算：<strong>{text}</strong>'
        f'<span style="font-size: 10px; color: var(--text-3); margin-left: 6px;">'
        f'（参考汇率，实际以支付时为准）</span></div>',
        unsafe_allow_html=True,
    )