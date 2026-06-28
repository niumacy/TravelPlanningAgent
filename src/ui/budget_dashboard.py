"""预算可视化仪表盘（v3 新增）。

提供三类可视化：
1. 顶部 3 个 metric 卡片（总预算 / 已规划 / 剩余）
2. 中部 Plotly 环形图（已规划 vs 剩余占比）
3. 下部 5 分类水平条形图 + 占比 + 超支预警

入口：render_budget_dashboard(plan) - 整块渲染到一个 card。
"""

from __future__ import annotations

from typing import Any

import streamlit as st

from src.ui.components import render_card, render_section_title


# 类别显示名映射（英文 → 中文）
CATEGORY_LABELS = {
    "transport": "✈️ 交通",
    "flight": "✈️ 交通",
    "train": "🚄 交通",
    "hotel": "🏨 住宿",
    "accommodation": "🏨 住宿",
    "meal": "🍽️ 餐饮",
    "food": "🍽️ 餐饮",
    "restaurant": "🍽️ 餐饮",
    "attraction": "🎫 门票",
    "ticket": "🎫 门票",
    "shopping": "🛍️ 购物",
    "misc": "📦 其他",
}

# 类别配色（按优先级：超支 > 警告 > 正常）
CATEGORY_COLOR_OVER = "#EF4444"  # 红
CATEGORY_COLOR_WARN = "#F59E0B"  # 黄
CATEGORY_COLOR_OK = "#6366F1"    # indigo（主色）


def _label(category: str) -> str:
    """把内部英文类别转中文显示。"""
    return CATEGORY_LABELS.get(category, f"📦 {category}")


def _classify(util_pct: float, over: bool) -> str:
    if over or util_pct > 100:
        return "over"
    if util_pct > 90:
        return "warn"
    return "ok"


def _row_html(label: str, allocated: float, spent: float,
              util_pct: float, over: bool) -> str:
    """单个分类的 HTML 行（带进度条 + 占比 + 超支标）。"""
    variant = _classify(util_pct, over)
    color = {
        "over": CATEGORY_COLOR_OVER,
        "warn": CATEGORY_COLOR_WARN,
        "ok": CATEGORY_COLOR_OK,
    }[variant]

    # 进度条宽度：最大 100%（视觉上不被超支撑爆），但旁边显示真实数字
    bar_pct = min(max(util_pct, 0), 100)
    remaining = allocated - spent

    over_tag = ""
    if variant == "over":
        over_tag = (
            f'<span class="ta-pill ta-pill-warn" '
            f'style="background: #FEE2E2; color: #B91C1C; '
            f'border-color: #FCA5A5; margin-left: 6px;">'
            f'超支 ¥{-remaining:,.0f}</span>'
        )
    elif variant == "warn":
        over_tag = (
            f'<span class="ta-pill ta-pill-warn" '
            f'style="background: #FEF3C7; color: #92400E; '
            f'border-color: #FDE68A; margin-left: 6px;">快用完</span>'
        )

    # 紧凑布局：左 18% 标签 + 22% 数字 + 60% 进度条
    return f"""
<div class="ta-bd-row" data-variant="{variant}">
    <div class="ta-bd-label">{label}{over_tag}</div>
    <div class="ta-bd-numbers">
        <span class="ta-bd-spent">¥{spent:,.0f}</span>
        <span class="ta-bd-divider">/</span>
        <span class="ta-bd-allocated">¥{allocated:,.0f}</span>
    </div>
    <div class="ta-bd-bar-wrap">
        <div class="ta-bd-bar" style="width: {bar_pct:.1f}%; background: {color};"></div>
    </div>
    <div class="ta-bd-pct" style="color: {color};">{util_pct:.0f}%</div>
</div>
"""


def render_budget_dashboard(plan: dict[str, Any]) -> None:
    """渲染整个预算仪表盘（3 个 metric + 环形图 + 分类明细）。

    Args:
        plan: agent.plan() 返回的字典
    """
    bs = plan.get("budget_summary", {}) or {}
    total_budget = float(bs.get("total_budget", 0) or 0)
    total_spent = float(bs.get("total_spent", 0) or 0)
    remaining = max(total_budget - total_spent, 0.0)
    util_pct = float(bs.get("utilization_pct", 0) or 0)
    over_budget = bs.get("is_over_budget", False)

    category_details = bs.get("category_details", {}) or {}
    # 按 spent 倒序排，最大在顶
    sorted_cats = sorted(
        category_details.items(),
        key=lambda kv: kv[1].get("spent", 0),
        reverse=True,
    )

    # ── 顶部 3 个 metric 卡片 ──────────────────────────────────────
    metric_color_remaining = "success" if remaining > 0 else "error"
    metric_color_used = "default" if not over_budget else "error"

    c1, c2, c3 = st.columns(3, gap="medium")
    with c1:
        st.markdown(
            f'<div class="ta-bd-metric">'
            f'<div class="ta-bd-metric-label">总预算</div>'
            f'<div class="ta-bd-metric-value">¥{total_budget:,.0f}</div>'
            f'<div class="ta-bd-metric-hint">{len(sorted_cats)} 个分类</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            f'<div class="ta-bd-metric ta-bd-metric-{"error" if over_budget else "primary"}">'
            f'<div class="ta-bd-metric-label">已规划</div>'
            f'<div class="ta-bd-metric-value">¥{total_spent:,.0f}</div>'
            f'<div class="ta-bd-metric-hint">'
            f'{"⚠️ 超支" if over_budget else f"使用率 {util_pct:.1f}%"}'
            f'</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            f'<div class="ta-bd-metric ta-bd-metric-success">'
            f'<div class="ta-bd-metric-label">剩余</div>'
            f'<div class="ta-bd-metric-value">¥{remaining:,.0f}</div>'
            f'<div class="ta-bd-metric-hint">'
            f'{(remaining / total_budget * 100) if total_budget else 0:.1f}% 可用'
            f'</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

    st.markdown('<div style="height: 12px;"></div>', unsafe_allow_html=True)

    # ── 环形图 + 分类明细 ──────────────────────────────────────────
    col_pie, col_list = st.columns([1, 1.4], gap="medium")

    with col_pie:
        _render_pie(total_spent, remaining, over_budget)

    with col_list:
        if sorted_cats:
            rows_html = ""
            for cat, detail in sorted_cats:
                rows_html += _row_html(
                    label=_label(cat),
                    allocated=float(detail.get("allocated", 0) or 0),
                    spent=float(detail.get("spent", 0) or 0),
                    util_pct=float(detail.get("utilization_pct", 0) or 0),
                    over=bool(detail.get("over_budget", False)),
                )
            st.markdown(rows_html, unsafe_allow_html=True)
        else:
            st.markdown(
                '<div style="color: var(--text-3); text-align: center; '
                'padding: 24px;">无分类预算数据</div>',
                unsafe_allow_html=True,
            )


def _render_pie(spent: float, remaining: float, over_budget: bool) -> None:
    """Plotly 环形图（已规划 vs 剩余）。"""
    try:
        import plotly.graph_objects as go
    except ImportError:
        st.markdown(
            '<div style="color: var(--text-3); font-size: 13px; '
            'padding: 20px;">未安装 plotly，跳过图表</div>',
            unsafe_allow_html=True,
        )
        return

    # 数据：始终 2 段（已花 / 剩余），包含 0 占比的特殊处理
    if spent <= 0 and remaining <= 0:
        st.markdown(
            '<div style="color: var(--text-3); font-size: 13px; '
            'padding: 20px; text-align: center;">无预算数据</div>',
            unsafe_allow_html=True,
        )
        return

    labels = ["已规划", "剩余"]
    values = [spent, max(remaining, 0.0001)]  # 剩余为 0 时给一个极小值防 0 占比
    colors = [
        "#EF4444" if over_budget else "#6366F1",  # 主色
        "#E0E7FF",  # 浅色背景
    ]

    fig = go.Figure(
        data=[
            go.Pie(
                labels=labels,
                values=values,
                hole=0.65,
                marker=dict(colors=colors, line=dict(color="#FFFFFF", width=2)),
                textinfo="none",
                sort=False,
                direction="clockwise",
                rotation=90,
            )
        ]
    )
    # 中心数字
    fig.add_annotation(
        text=f"¥{spent:,.0f}",
        x=0.5, y=0.55,
        font=dict(size=22, color="var(--text-1)", family="var(--font-sans)"),
        showarrow=False,
    )
    fig.add_annotation(
        text="已规划",
        x=0.5, y=0.42,
        font=dict(size=11, color="var(--text-3)"),
        showarrow=False,
    )

    fig.update_layout(
        margin=dict(t=10, b=10, l=10, r=10),
        showlegend=True,
        legend=dict(
            orientation="h",
            yanchor="bottom", y=-0.05,
            xanchor="center", x=0.5,
            font=dict(size=11, color="var(--text-2)"),
            bgcolor="rgba(0,0,0,0)",
        ),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=220,
    )
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})