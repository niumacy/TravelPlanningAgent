"""可复用的 Streamlit UI 组件。

基于 styles.py 的 CSS 类提供高层渲染函数。
所有组件都返回 HTML 字符串，调用方使用 st.markdown(..., unsafe_allow_html=True) 渲染。
"""

from __future__ import annotations

from typing import Any


# ============================================================
# Header Bar（顶部品牌栏）
# ============================================================
def render_header() -> str:
    """渲染顶部品牌栏（精简版，仅 logo + 名称 + 标签，无 tabs）。

    注意：页面级 tabs 由 Streamlit 原生 st.tabs() 渲染，
    这里只渲染品牌信息，避免重复显示且无功能。
    """
    return """
<div class="ta-header">
    <div class="ta-brand">
        <div class="ta-brand-icon">✈</div>
        <div>
            <div class="ta-brand-name">TravelAgent</div>
        </div>
        <span class="ta-brand-tag">智能差旅规划</span>
    </div>
    <div style="width: 60px;"></div>
</div>
"""


# ============================================================
# Card（卡片容器）
# ============================================================
def render_card(content_html: str, title: str | None = None,
                tag: str | None = None) -> str:
    """渲染一个带标题的卡片。

    Args:
        content_html: 卡片内部 HTML（已经渲染好的内容）。
        title: 卡片标题（可选，None 则不显示标题栏）。
        tag: 右上角标签文字（可选）。
    """
    if title is None:
        return f'<div class="ta-card">{content_html}</div>'

    tag_html = f'<span class="ta-card-tag">{tag}</span>' if tag else ""

    return f"""
<div class="ta-card">
    <div class="ta-card-header">
        <span class="ta-card-title">{title}</span>
        {tag_html}
    </div>
    {content_html}
</div>
"""


# ============================================================
# Status Banner（状态横幅）
# ============================================================
def render_status_banner(message: str) -> str:
    """渲染顶部状态横幅（带绿色状态点）。"""
    return f"""
<div class="ta-status-banner">
    <div class="ta-status-dot"></div>
    <span>{message}</span>
</div>
"""


# ============================================================
# Metric Grid（4 列指标网格）
# ============================================================
def render_metric_grid(metrics: list[dict[str, str]]) -> str:
    """渲染 4 列指标卡。

    Args:
        metrics: 每项必须包含 label / value，可选 delta / color。
            color 可选: 'default' | 'primary' | 'success'
    """
    items_html = ""
    for m in metrics:
        color_class = m.get("color", "default")
        color_cls = f" {color_class}" if color_class != "default" else ""
        delta = m.get("delta", "")
        delta_html = f'<div class="ta-metric-delta">{delta}</div>' if delta else ""
        items_html += f"""
<div class="ta-metric">
    <div class="ta-metric-label">{m['label']}</div>
    <div class="ta-metric-value{color_cls}">{m['value']}</div>
    {delta_html}
</div>
"""

    return f'<div class="ta-metric-grid">{items_html}</div>'


# ============================================================
# Pill（标签）
# ============================================================
def render_pill(text: str, variant: str = "default") -> str:
    """渲染一个小标签。

    Args:
        text: 标签文字。
        variant: 'default' | 'rating' | 'price' | 'star'
    """
    return f'<span class="ta-pill ta-pill-{variant}">{text}</span>'


# ============================================================
# Chat Bubble（对话气泡）
# ============================================================
def render_chat_bubble(role: str, name: str, time: str, content: str) -> str:
    """渲染对话气泡。

    Args:
        role: 'user' | 'assistant'
        name: 显示名（'你' 或 'TravelAgent'）。
        time: 时间字符串（'HH:MM:SS'）。
        content: 气泡内容（已转义的 HTML）。
    """
    avatar = "👤" if role == "user" else "🤖"
    avatar_cls = "user" if role == "user" else "bot"
    bubble_cls = "user" if role == "user" else "bot"

    return f"""
<div class="ta-chat">
    <div class="ta-chat-meta">
        <div class="ta-chat-avatar {avatar_cls}">{avatar}</div>
        <span class="ta-chat-name">{name}</span>
        <span class="ta-chat-time">{time}</span>
    </div>
    <div class="ta-chat-bubble {bubble_cls}">{content}</div>
</div>
"""


# ============================================================
# Day Card（每日行程卡片）
# ============================================================
def render_day_card(day_num: int, title: str, date: str,
                    cost: str, left_col_html: str,
                    right_col_html: str) -> str:
    """渲染每日行程大卡片（左右两栏布局）。

    Args:
        day_num: 第几天 (1, 2, 3...)。
        title: 当日主题（如 '北京 → 昆明 · 抵达与适应'）。
        date: 日期（如 '2026-07-15 · 周三'）。
        cost: 当日花费（HTML 已格式化，如 '¥1,580'）。
        left_col_html: 左栏内容（交通/住宿）。
        right_col_html: 右栏内容（景点/餐食）。
    """
    return f"""
<div class="ta-day-card">
    <div class="ta-day-card-header">
        <div class="ta-day-number">D{day_num}</div>
        <div class="ta-day-info">
            <div class="ta-day-title">{title}</div>
            <div class="ta-day-date">{date}</div>
        </div>
        <div class="ta-day-cost">当日花费 <strong>{cost}</strong></div>
    </div>
    <div class="ta-day-body">
        <div class="ta-day-col">{left_col_html}</div>
        <div class="ta-day-col">{right_col_html}</div>
    </div>
</div>
"""


# ============================================================
# Day Section（行程小节）
# ============================================================
def render_day_section(icon: str, label: str, content_html: str,
                       icon_bg: str = "default") -> str:
    """渲染行程中的一个 section（如 交通/住宿/上午景点）。

    Args:
        icon: emoji 图标（如 '🚄'）。
        label: 标签文字（如 '交通'）。
        content_html: section 主体内容 HTML。
        icon_bg: 图标背景色 'default' | 'transport' | 'hotel' |
            'morning' | 'afternoon' | 'meal'
    """
    icon_cls = f" {icon_bg}" if icon_bg != "default" else ""
    return f"""
<div class="ta-day-section">
    <div class="ta-section-label">
        <span class="ta-section-icon{icon_cls}">{icon}</span>
        {label}
    </div>
    {content_html}
</div>
"""


# ============================================================
# Item（行程条目）
# ============================================================
def render_item(name: str, meta_pills: list[dict[str, str]]) -> str:
    """渲染行程中的一个条目（名称 + 标签组合）。

    Args:
        name: 条目名称（如 '石林风景区'）。
        meta_pills: 标签列表，每项 {'text': '⭐ 4.8', 'variant': 'rating'}。
    """
    pills_html = ""
    for p in meta_pills:
        pills_html += render_pill(p["text"], p.get("variant", "default"))
    return f"""
<div class="ta-item-name">{name}</div>
<div class="ta-item-meta">{pills_html}</div>
"""


# ============================================================
# Constraint Check（约束检查）
# ============================================================
def render_constraint(name: str, ok: bool) -> str:
    """渲染单个约束检查项。

    Args:
        name: 约束名称（如 '预算'）。
        ok: 是否满足。
    """
    status_cls = "ok" if ok else "warn"
    icon = "✓" if ok else "!"
    state = "满足" if ok else "警告"
    return f"""
<div class="ta-constraint {status_cls}">
    <div class="ta-constraint-icon">{icon}</div>
    <div class="ta-constraint-text">{name} {state}</div>
</div>
"""


# ============================================================
# Budget Progress Bar（预算进度条）
# ============================================================
def render_progress(percent: float, variant: str = "ok") -> str:
    """渲染单条进度条。

    Args:
        percent: 0-100。
        variant: 'ok' | 'warn' | 'over'
    """
    pct = max(0, min(100, percent))
    return f"""
<div class="ta-progress">
    <div class="ta-progress-bar {variant}" style="width: {pct:.1f}%"></div>
</div>
"""


def render_score_card(
    grade: str,
    score: float,
    passed: int,
    total: int,
    warnings_count: int,
    detail: list[dict[str, Any]],
) -> str:
    """约束评分卡：A+/A/B/C 四级评定。

    Args:
        grade: 等级 "A+" / "A" / "B" / "C"
        score: 0-100 分数
        passed: 通过项数
        total: 总项数
        warnings_count: 警告数
        detail: [{"name": "预算", "ok": True, "note": "..."}, ...]
    """
    grade_color = {
        "A+": "#10B981",  # 绿
        "A": "#6366F1",   # 主色
        "B": "#F59E0B",   # 黄
        "C": "#EF4444",   # 红
    }.get(grade, "#6B7280")

    grade_bg = {
        "A+": "linear-gradient(135deg, #ECFDF5 0%, #D1FAE5 100%)",
        "A":  "linear-gradient(135deg, #EEF2FF 0%, #E0E7FF 100%)",
        "B":  "linear-gradient(135deg, #FFFBEB 0%, #FEF3C7 100%)",
        "C":  "linear-gradient(135deg, #FEF2F2 0%, #FEE2E2 100%)",
    }.get(grade, "#F9FAFB")

    items_html = ""
    for d in detail:
        icon = "✅" if d.get("ok") else "❌"
        color = "var(--success)" if d.get("ok") else "var(--error)"
        note = d.get("note", "")
        items_html += f"""
<div class="ta-score-item">
    <span style="font-size: 14px;">{icon}</span>
    <span style="color: var(--text-2); font-weight: 500; font-size: 13px;">{d.get('name', '')}</span>
    <span style="color: {color}; font-size: 11px; font-weight: 500; margin-left: auto;">{note}</span>
</div>
"""

    return f"""
<div class="ta-score-card" style="background: {grade_bg};">
    <div class="ta-score-left">
        <div class="ta-score-grade" style="color: {grade_color};">{grade}</div>
        <div class="ta-score-meta">
            <div class="ta-score-score" style="color: {grade_color};">{score:.0f}<span style="font-size: 14px; color: var(--text-3);"> / 100</span></div>
            <div class="ta-score-hint">{passed} / {total} 项通过{'  ·  ' + str(warnings_count) + ' 条警告' if warnings_count else ''}</div>
        </div>
    </div>
    <div class="ta-score-right">
        {items_html}
    </div>
</div>
"""


# ============================================================
# Timeline Item（推理链路 step）
# ============================================================
def render_timeline_step(step_num: int, thought: str, action: str,
                         observation: str = "") -> str:
    """渲染推理链路的一个 step（时间线样式）。

    Args:
        step_num: 步骤序号。
        thought: 思考内容。
        action: 动作（工具调用）。
        observation: 观察结果（可选）。
    """
    from html import escape, unescape
    from html.parser import HTMLParser

    class _TagStripper(HTMLParser):
        def __init__(self):
            super().__init__()
            self.result = []

        def handle_data(self, data: str) -> None:
            self.result.append(data)

        def get_text(self) -> str:
            return "".join(self.result)

    def _clean(s: str) -> str:
        if not s:
            return ""
        s = unescape(s)
        try:
            parser = _TagStripper()
            parser.feed(s)
            return parser.get_text().strip()
        except Exception:
            import re
            return re.sub(r"<[^>]*>", "", s).strip()

    thought_clean = _clean(thought)
    action_clean = _clean(action)
    obs_clean = _clean(observation)

    thought_html = f"""
<div class="ta-tl-block thought">
    <div class="ta-tl-block-label">💭 Thought</div>
    <div class="ta-tl-block-content">{escape(thought_clean[:300])}</div>
</div>
"""
    action_html = f"""
<div class="ta-tl-block action">
    <div class="ta-tl-block-label">🎯 Action</div>
    <div class="ta-tl-block-content"><code>{escape(action_clean[:200])}</code></div>
</div>
"""
    obs_html = f"""
<div class="ta-tl-block observation">
    <div class="ta-tl-block-label">👁️ Observation</div>
    <div class="ta-tl-block-content">{escape(obs_clean[:300])}</div>
</div>
""" if obs_clean else ""

    return f"""
<div class="ta-timeline-item">
    <div class="ta-timeline-dot"></div>
    <div class="ta-timeline-step">Step {escape(str(step_num))}</div>
    {thought_html}
    {action_html}
    {obs_html}
</div>
"""


# ============================================================
# Chip（建议芯片）
# ============================================================
def render_chips(items: list[str]) -> str:
    """渲染一行建议芯片。

    Args:
        items: 每个元素形如 '云南 7天自然风光'（会前面加 🏔️ 图标）。
    """
    icons = ["🏔️", "🏖️", "🏛️", "🍜"]
    chips_html = ""
    for i, text in enumerate(items):
        icon = icons[i % len(icons)]
        chips_html += f'<span class="ta-chip"><span class="ta-chip-icon">{icon}</span>{text}</span>'
    return f'<div class="ta-chips">{chips_html}</div>'


# ============================================================
# Section Header（小节标题）
# ============================================================
def render_section_title(text: str, hint: str = "") -> str:
    """渲染一个小节标题（h3 级别）。

    Args:
        text: 标题文字。
        hint: 右侧辅助说明（可选）。

    Returns:
        标准 markdown 标题字符串，调用方可用普通 st.markdown() 渲染。
        —— 故意不用 HTML 自闭合标签（div/h3/span），避免 streamlit 浏览器
        markdown 解析器把 </div></h3></span> 当文本显示。
    """
    if hint:
        # 用 markdown 的水平分隔（em + 灰色 hint 文本）
        return f"\n\n#### {text}  ·  *{hint}*\n\n"
    return f"\n\n#### {text}\n\n"
