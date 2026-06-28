"""灵感模式 UI（v4 新增）。

详情：
|- 顶部 4 个分类过滤 chip
|- 响应式卡片网格（每行 4 个）
|- 卡片 = 封面图 + icon + 标题 + 标签 + 元信息 + CTA
|- 点击 → 自动填入输入框 + 切回新规划
"""

from __future__ import annotations

import base64
import mimetypes
import os
from html import escape
from typing import Any

import streamlit as st


TAGS = [
    {"key": "all",        "label": "🌍 全部"},
    {"key": "海滨度假",    "label": "🏖 海滨"},
    {"key": "文化古迹",    "label": "🏯 文化"},
    {"key": "美食之旅",    "label": "🍜 美食"},
    {"key": "山水风光",    "label": "⛰ 山水"},
    {"key": "城市探索",    "label": "🏙 城市"},
    {"key": "户外冒险",    "label": "🎒 户外"},
]


def _project_root() -> str:
    """返回项目根目录（TravelPlanningAgent/）。"""
    return os.path.dirname(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    )


def _resolve_image_src(image: str | None) -> str | None:
    """把 image 字段解析为浏览器可用的 src。

    - http(s) URL → 原样返回
    - 本地相对路径 → 转 base64 data URL（避免依赖 CDN）
    - 文件不存在 / 出错 → 返回 None（让 fallback 接管）
    """
    if not image:
        return None
    if image.startswith(("http://", "https://", "data:")):
        return image
    abs_path = os.path.join(_project_root(), image)
    if not os.path.isfile(abs_path):
        return None
    try:
        mime, _ = mimetypes.guess_type(abs_path)
        if not mime:
            mime = "image/png" if abs_path.lower().endswith(".png") else "image/jpeg"
        with open(abs_path, "rb") as f:
            b64 = base64.b64encode(f.read()).decode("ascii")
        return f"data:{mime};base64,{b64}"
    except Exception:
        return None


def render_inspiration_grid(items: list[dict[str, Any]]) -> None:
    """渲染卡片网格（每行 4 个）。"""
    cards_per_row = 4
    for row_start in range(0, len(items), cards_per_row):
        row_items = items[row_start:row_start + cards_per_row]
        cols = st.columns(len(row_items), gap="small")
        for col, item in zip(cols, row_items):
            with col:
                _render_card(item, key_suffix=row_start)


def _render_card(item: dict[str, Any], key_suffix: int = 0) -> None:
    """渲染单个灵感卡。"""
    img_src = _resolve_image_src(item.get("image"))
    fallback_bg = item.get("color", "#6366F1")
    icon = item.get("icon", "🌍")

    img_html = ""
    if img_src:
        img_html = (
            f'<img src="{escape(img_src, quote=True)}" '
            f'class="ta-insp-img" '
            f'onerror="this.onerror=null;'
            f'this.outerHTML=\'<div class=&quot;ta-insp-fallback&quot; '
            f'style=&quot;background:linear-gradient(135deg,{fallback_bg}22 0%,'
            f'{fallback_bg}44 100%);&quot;>'
            f'<div class=&quot;ta-insp-fallback-icon&quot;>{icon}</div>'
            f'</div>\'" />'
        )
    else:
        # 本地图片缺失或 URL 无效，直接显示 fallback
        img_html = (
            f'<div class="ta-insp-fallback" '
            f'style="background:linear-gradient(135deg,{fallback_bg}22 0%,'
            f'{fallback_bg}44 100%);">'
            f'<div class="ta-insp-fallback-icon">{icon}</div></div>'
        )

    highlights = " · ".join(item.get("highlights", [])[:3])

    card_html = f"""
<div class="ta-insp-card">
    {img_html}
    <div class="ta-insp-overlay"></div>
    <div class="ta-insp-tag">{escape(item.get('tag', ''))}</div>
    <div class="ta-insp-body">
        <div class="ta-insp-title">
            <span class="ta-insp-icon">{item.get('icon', '🌍')}</span>
            {escape(item.get('title', ''))}
        </div>
        <div class="ta-insp-meta">
            <span>📅 {escape(item.get('duration', ''))}</span>
            <span>💰 {escape(item.get('budget', ''))}</span>
            <span>🌤 {escape(item.get('season', ''))}</span>
        </div>
        <div class="ta-insp-highlights">{escape(highlights)}</div>
    </div>
</div>
"""
    st.markdown(card_html, unsafe_allow_html=True)

    # CTA 按钮
    if st.button(
        "✨ 用此灵感",
        key=f"insp_{key_suffix}_{item.get('title', '')[:6]}",
        use_container_width=True,
    ):
        st.session_state.user_input_draft = item.get("request", "")
        st.toast(f"✅ 已填入『{item.get('title', '')}』，点「🚀 开始规划」", icon="✨")
        st.rerun()


def render_inspiration_view() -> None:
    """渲染完整的灵感模式视图。"""
    from src.data.inspirations import list_inspirations, filter_by_tag

    st.markdown(
        '<div style="font-size: 18px; font-weight: 700; '
        'color: var(--text-1); margin-bottom: 6px;">'
        '💡 不知道去哪？看看这些精选目的地</div>'
        '<div style="font-size: 12px; color: var(--text-3); '
        'margin-bottom: 16px;">'
        '点击卡片 → 自动填入需求 → 一键生成行程</div>',
        unsafe_allow_html=True,
    )

    # 分类过滤
    if "inspiration_tag" not in st.session_state:
        st.session_state.inspiration_tag = "all"

    tag_cols = st.columns(len(TAGS), gap="small")
    for col, tag in zip(tag_cols, TAGS):
        with col:
            is_active = st.session_state.inspiration_tag == tag["key"]
            if st.button(
                tag["label"],
                key=f"tag_{tag['key']}",
                use_container_width=True,
                type="primary" if is_active else "secondary",
            ):
                st.session_state.inspiration_tag = tag["key"]
                st.rerun()

    st.markdown('<div style="height: 8px;"></div>', unsafe_allow_html=True)

    # 过滤
    tag = st.session_state.inspiration_tag
    if tag == "all":
        items = list_inspirations()
    else:
        items = filter_by_tag(tag)

    if not items:
        st.markdown(
            '<div style="color: var(--text-3); text-align: center; '
            'padding: 24px;">该分类暂无灵感</div>',
            unsafe_allow_html=True,
        )
        return

    st.caption(f"共 {len(items)} 个目的地")
    render_inspiration_grid(items)
