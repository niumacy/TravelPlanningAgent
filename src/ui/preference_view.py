"""偏好画像可视化（v3 新增）。

把 plan.preferences 渲染成『雷达图 + 关键属性』，
让用户感知 Agent 真的『理解』自己。
"""

from __future__ import annotations

from typing import Any

import streamlit as st

from src.ui.components import render_card, render_section_title


# 偏好 → 雷达图维度
RADAR_DIMS = [
    {"key": "budget",      "label": "💰 预算敏感度", "max": 10},
    {"key": "comfort",     "label": "🛏️ 舒适度",      "max": 5},
    {"key": "adventure",   "label": "🏔️ 冒险度",      "max": 10},
    {"key": "culture",     "label": "🏛️ 文化深度",    "max": 10},
    {"key": "foodie",      "label": "🍜 美食追求",    "max": 10},
    {"key": "pace",        "label": "🏃 行程节奏",    "max": 10},
]


def _travel_style_score(style: str) -> dict[str, int]:
    """根据 travel_style 反推各维度分。"""
    style = (style or "normal").lower()
    if style == "luxury":
        return {"budget": 3, "comfort": 5, "adventure": 4,
                "culture": 6, "foodie": 7, "pace": 3}
    if style == "budget":
        return {"budget": 10, "comfort": 3, "adventure": 6,
                "culture": 5, "foodie": 4, "pace": 7}
    if style == "adventure":
        return {"budget": 7, "comfort": 2, "adventure": 10,
                "culture": 4, "foodie": 4, "pace": 9}
    # normal
    return {"budget": 6, "comfort": 3, "adventure": 5,
            "culture": 6, "foodie": 6, "pace": 6}


def render_preference_profile(plan: dict[str, Any]) -> None:
    """渲染偏好画像面板（侧边栏内）。"""
    prefs = plan.get("preferences") or {}
    if not prefs:
        st.caption("暂无偏好数据")
        return

    # ── 关键属性卡 ──
    st.markdown(
        '<div style="font-size: 12px; font-weight: 600; '
        'color: var(--text-2); margin-bottom: 8px;">👤 偏好画像</div>',
        unsafe_allow_html=True,
    )

    fields = [
        ("🎯 目的地", prefs.get("destination", "待定")),
        ("📅 天数", f"{prefs.get('duration', '—')} 天"),
        ("💰 预算", f"¥{prefs.get('total_budget', 0):,.0f}"
                     if prefs.get("total_budget") else "未指定"),
        ("🏨 酒店", f"{prefs.get('hotel_star', '—')} 星起"),
        ("👥 人数", f"{prefs.get('travelers', 1)} 人"),
        ("🚆 交通", {
            "any": "不限", "train": "火车优先",
            "flight": "飞机优先"
        }.get(prefs.get("transport_preference", "any"), "不限")),
        ("🌶️ 风格", {
            "luxury": "奢华", "budget": "经济",
            "adventure": "冒险", "normal": "舒适"
        }.get(prefs.get("travel_style", "normal"), "舒适")),
    ]

    rows_html = ""
    for label, value in fields:
        rows_html += f"""
<div class="ta-pref-row">
    <span class="ta-pref-label">{label}</span>
    <span class="ta-pref-value">{value}</span>
</div>
"""
    st.markdown(rows_html, unsafe_allow_html=True)

    # 饮食禁忌
    restrictions = prefs.get("dietary_restrictions") or []
    if restrictions:
        chips = " ".join(
            f'<span class="ta-pill ta-pill-warn">{r}</span>'
            for r in restrictions
        )
        st.markdown(
            f'<div style="font-size: 11px; color: var(--text-3); '
            f'margin: 6px 0 4px;">饮食禁忌</div>'
            f'<div>{chips}</div>',
            unsafe_allow_html=True,
        )

    # ── 雷达图 ──
    scores = _travel_style_score(prefs.get("travel_style", "normal"))
    try:
        import plotly.graph_objects as go
        categories = [d["label"] for d in RADAR_DIMS]
        values = [scores.get(d["key"], 5) for d in RADAR_DIMS]
        values.append(values[0])  # 闭合
        categories.append(categories[0])

        fig = go.Figure()
        fig.add_trace(go.Scatterpolar(
            r=values,
            theta=categories,
            fill="toself",
            fillcolor="rgba(99, 102, 241, 0.15)",
            line=dict(color="#6366F1", width=2),
            marker=dict(size=6, color="#6366F1"),
            name="偏好",
            hoverinfo="r+theta",
        ))
        fig.update_layout(
            polar=dict(
                radialaxis=dict(
                    visible=True,
                    range=[0, 10],
                    tickfont=dict(size=9, color="#9CA3AF"),
                    gridcolor="#E5E7EB",
                ),
                angularaxis=dict(
                    tickfont=dict(size=11, color="#374151"),
                    gridcolor="#E5E7EB",
                ),
                bgcolor="rgba(0,0,0,0)",
            ),
            margin=dict(t=20, b=20, l=40, r=40),
            height=240,
            paper_bgcolor="rgba(0,0,0,0)",
            showlegend=False,
        )
        st.plotly_chart(fig, use_container_width=True,
                        config={"displayModeBar": False})
    except ImportError:
        pass


def render_preference_profile_compact(plan: dict[str, Any]) -> None:
    """紧凑版偏好画像（详情页内嵌）。"""
    prefs = plan.get("preferences") or {}
    if not prefs:
        return

    render_preference_profile(plan)