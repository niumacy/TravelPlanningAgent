"""多 Agent 协作拓扑图（v3 新增）。

用纯 HTML/CSS 绘制 —— 零依赖、可主题、跨平台。

布局：
                ┌─────────┐
                │ Coordinator │
                │ 协调者 Agent │
                └─────┬───────┘
       ┌────────────┼────────────┬─────────────┐
       ▼            ▼            ▼             ▼
  ┌────────┐  ┌─────────┐  ┌──────────┐  ┌──────────┐
  │Preference│ │ Budget  │  │  Planner │  │  Adjuster│
  │ 偏好 Agent │ │预算 Agent│  │ 规划 Agent│  │ 调整 Agent│
  └────┬───┘  └────┬────┘  └────┬─────┘  └────┬─────┘
       │            │             │              │
       └────────────┴─────┬───────┴──────────────┘
                          ▼
                  ┌──────────────┐
                  │  Tool Layer  │
                  │  工具层（7个）│
                  └──────────────┘
"""

from __future__ import annotations

import streamlit as st
import streamlit.components.v1 as components

from src.ui.components import render_section_title


AGENTS = [
    {
        "id": "preference",
        "icon": "👤",
        "name": "Preference Agent",
        "label": "偏好提取",
        "color": "#6366F1",
        "bg": "#EEF2FF",
        "tasks": ["提取目的地", "预算 / 天数", "饮食禁忌", "酒店星级"],
    },
    {
        "id": "budget",
        "icon": "💰",
        "name": "Budget Agent",
        "label": "预算分配",
        "color": "#10B981",
        "bg": "#ECFDF5",
        "tasks": ["交通 40%", "住宿 25%", "餐饮 15%", "门票 20%"],
    },
    {
        "id": "planner",
        "icon": "🧠",
        "name": "Planner Agent",
        "label": "ReAct 规划",
        "color": "#F59E0B",
        "bg": "#FFFBEB",
        "tasks": ["Thought → Action", "Observation", "多日循环", "状态机"],
    },
    {
        "id": "adjuster",
        "icon": "🔄",
        "name": "Adjuster Agent",
        "label": "动态调整",
        "color": "#EC4899",
        "bg": "#FDF2F8",
        "tasks": ["意图解析", "增量重排", "保持上下文"],
    },
]

TOOLS = [
    {"icon": "✈️", "name": "query_flights",      "color": "#6366F1"},
    {"icon": "🚄", "name": "query_trains",        "color": "#10B981"},
    {"icon": "🏨", "name": "query_hotels",        "color": "#F59E0B"},
    {"icon": "🍽️", "name": "query_restaurants",  "color": "#EC4899"},
    {"icon": "🎫", "name": "recommend_attractions","color": "#8B5CF6"},
    {"icon": "📍", "name": "location_search",     "color": "#14B8A6"},
    {"icon": "🔍", "name": "query_attraction_details","color": "#F97316"},
]


def _agent_card(agent: dict) -> str:
    tasks_html = " · ".join(agent["tasks"][:3])
    return f"""
<div class="ta-topo-agent" style="
    border: 1px solid {agent['color']}40;
    background: {agent['bg']};
">
    <div class="ta-topo-agent-icon" style="color: {agent['color']};">
        {agent['icon']}
    </div>
    <div class="ta-topo-agent-name">{agent['name']}</div>
    <div class="ta-topo-agent-label" style="color: {agent['color']};">
        {agent['label']}
    </div>
    <div class="ta-topo-agent-tasks">{tasks_html}</div>
</div>
"""


def render_topology() -> None:
    """渲染多 Agent 拓扑图。

    实现策略：
    - 用 ``components.html``（原生 iframe）渲染完整 HTML，
      完全绕开 Streamlit markdown 解析器，彻底规避 ``<br/>`` 等标签
      触发字面量渲染的已知问题。
    - CSS 硬编码颜色值，不依赖 iframe 穿透主页面 CSS 变量。
    """
    coordinator = """
<div class="ta-topo-coordinator">
    <div class="ta-topo-coord-icon">🎯</div>
    <div class="ta-topo-coord-name">Coordinator</div>
    <div class="ta-topo-coord-label">协调者 Agent · 任务编排</div>
</div>
"""

    tools_html = "".join(
        f'<span class="ta-topo-tool" style="color: {t["color"]}; '
        f'border-color: {t["color"]}40;">'
        f'{t["icon"]} {t["name"]}</span>'
        for t in TOOLS
    )

    agents_html = "".join(_agent_card(a) for a in AGENTS)

    # ── 完整 HTML（CSS 变量已硬编码，不依赖主页面 iframe 穿透） ──
    html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}

  body {{
    background: transparent;
    font-family: 'JetBrains Mono', 'SF Mono', Menlo, monospace;
    padding: 0;
  }}

  .ta-topo-wrap {{
    background: #FFFFFF;
    border: 1px solid #E5E7EB;
    border-radius: 12px;
    padding: 24px;
    box-shadow: 0 1px 2px rgba(16, 24, 40, 0.04);
  }}

  .ta-topo-coordinator {{
    text-align: center;
    background: linear-gradient(135deg, #4F46E5 0%, #6366F1 100%);
    color: white;
    border-radius: 12px;
    padding: 16px;
    max-width: 360px;
    margin: 0 auto;
    box-shadow: 0 4px 12px rgba(99, 102, 241, 0.25);
  }}
  .ta-topo-coord-icon {{ font-size: 32px; margin-bottom: 4px; }}
  .ta-topo-coord-name {{ font-size: 16px; font-weight: 700; }}
  .ta-topo-coord-label {{ font-size: 11px; opacity: 0.85; margin-top: 2px; }}

  .ta-topo-arrow-down {{
    text-align: center;
    font-size: 20px;
    color: #9CA3AF;
    margin: 8px 0;
    letter-spacing: 8px;
  }}

  .ta-topo-agents {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 12px;
    margin-bottom: 8px;
  }}
  .ta-topo-agent {{
    border-radius: 10px;
    padding: 14px 12px;
    text-align: center;
    transition: all 0.2s ease;
  }}
  .ta-topo-agent:hover {{
    transform: translateY(-2px);
    box-shadow: 0 1px 3px rgba(16, 24, 40, 0.06), 0 1px 2px rgba(16, 24, 40, 0.04);
  }}
  .ta-topo-agent-icon {{ font-size: 28px; }}
  .ta-topo-agent-name {{
    font-size: 13px;
    font-weight: 600;
    color: #111827;
    margin-top: 4px;
  }}
  .ta-topo-agent-label {{
    font-size: 12px;
    font-weight: 500;
    margin-top: 2px;
  }}
  .ta-topo-agent-tasks {{
    font-size: 10px;
    color: #6B7280;
    margin-top: 6px;
    line-height: 1.4;
  }}

  .ta-topo-tools {{
    margin-top: 8px;
    padding-top: 16px;
    border-top: 1px dashed #E5E7EB;
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    justify-content: center;
  }}
  .ta-topo-tool {{
    background: #F9FAFB;
    border: 1px solid;
    border-radius: 999px;
    padding: 4px 10px;
    font-size: 11px;
    font-family: 'JetBrains Mono', 'SF Mono', Menlo, monospace;
  }}

  .ta-topo-meta {{
    text-align: center;
    font-size: 11px;
    color: #6B7280;
    margin-top: 12px;
  }}

  @media (max-width: 768px) {{
    .ta-topo-agents {{ grid-template-columns: repeat(2, 1fr); }}
  }}
</style>
</head>
<body>
<div class="ta-topo-wrap">
    {coordinator}
    <div class="ta-topo-arrow-down">│<br>│<br>▼</div>
    <div class="ta-topo-agents">
        {agents_html}
    </div>
    <div class="ta-topo-arrow-down">▼</div>
    <div class="ta-topo-tools">
        <span style="font-size: 11px; color: #6B7280; margin-right: 4px;">🔧 Tool Layer ·</span>
        {tools_html}
    </div>
    <div class="ta-topo-meta">
        协调者通过 ReAct 循环调用 · 状态机驱动 · 每步 Thought → Action → Observation
    </div>
</div>
</body>
</html>"""

    # components.html 走原生 iframe，完全绕开 Streamlit markdown 解析器
    components.html(html, height=680, scrolling=False)