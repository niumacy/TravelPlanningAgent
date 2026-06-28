"""Streamlit Web 界面（重构版 v2）。

启动方式：
    python -m src --web            # 默认端口 7860
    python -m src --web --port X   # 自定义端口

特性（v2）：
    1. 现代 SaaS 控制台风格：Linear / Stripe / Cloudflare 调性
    2. 设计令牌统一在 src/ui/styles.py（CSS 变量）
    3. 可复用组件集中在 src/ui/components.py
    4. 三标签页：新规划 / 行程详情 / 推理链路
    5. 侧边栏实时显示预算分布（单色 indigo 渐变饼图）
    6. 完整 ReAct 推理链路时间线可视化
"""

from __future__ import annotations

import sys
import json
import time
from pathlib import Path
from datetime import datetime

# 确保 src 在 path 中
PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# ── Streamlit 页面配置（必须在第一次 import streamlit 时设置） ──────────
import streamlit as st

st.set_page_config(
    page_title="TravelAgent — 智能差旅规划",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        "About": "TravelAgent 是基于多 Agent 协作的智能差旅规划系统，"
                 "支持 ReAct 推理、预算管理、约束验证和动态调整。",
        "Get Help": None,
        "Report a bug": None,
    },
)

# ── 加载全局样式 ─────────────────────────────────────────────────────
from src.ui.styles import GLOBAL_CSS
from src.ui.components import (
    render_header, render_card, render_status_banner,
    render_metric_grid, render_pill, render_chat_bubble,
    render_day_card, render_day_section, render_item,
    render_constraint, render_progress, render_timeline_step,
    render_chips, render_section_title, render_score_card,
)
from src.ui.budget_dashboard import render_budget_dashboard

st.markdown(GLOBAL_CSS, unsafe_allow_html=True)

from src.config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEFAULT_MODEL
from src.enhanced_agent import EnhancedTravelAgent
from src.api_client import APIClient


# ── 工具函数 ──────────────────────────────────────────────────────────
def _build_llm_wrapper(api_client: APIClient, model: str) -> object:
    """构造一个仅暴露 .chat(messages) 接口的轻量包装，让 EnhancedTravelAgent 适配。"""

    class _LLMWrapper:
        def chat(self, messages, **kwargs):
            return api_client.chat(
                model=model, messages=messages, **kwargs
            )

    return _LLMWrapper()


@st.cache_resource(show_spinner="🤖 正在初始化 Agent ...")
def _init_agent(api_key: str, base_url: str, model: str) -> EnhancedTravelAgent:
    """缓存式 Agent 初始化：避免每次按钮点击都重新加载。"""
    if not api_key:
        raise ValueError("API Key 为空，请在侧边栏填入或配置 .env 文件")

    api_client = APIClient(
        api_key=api_key,
        base_url=base_url,
        model=model,
    )
    llm_wrapper = _build_llm_wrapper(api_client, model)
    # 注意：EnhancedTravelAgent.__init__ 的第一个参数叫 llm_model，
    # 不能用 llm= 否则会报 "got an unexpected keyword argument 'llm'"。
    return EnhancedTravelAgent(llm_model=llm_wrapper)


def _build_adjust_note(
    user_modification: str, new_plan: dict, current_plan: dict | None = None
) -> str:
    """生成微调结果的对话气泡文本：变更说明 + 总花费 + 受影响天。"""
    total_cost = float(new_plan.get("total_cost", 0) or 0)
    budget_summary = new_plan.get("budget_summary", {}) or {}
    total_budget = float(budget_summary.get("total_budget", 0) or 0)
    remaining = total_budget - total_cost
    util_pct = budget_summary.get("utilization_pct", 0)

    # 改了什么天
    affected = []
    for d in new_plan.get("itinerary", []) or []:
        if d.get("status") in ("replanned", "needs_rerun"):
            affected.append(d.get("day"))
    # fallback：从 modification_summary 读 target_days
    if not affected:
        ms = new_plan.get("modification_summary", {}) or {}
        affected = ms.get("target_days", []) or []

    # 与原 plan 对比差额
    delta_line = ""
    if current_plan:
        old_cost = float(current_plan.get("total_cost", 0) or 0)
        if old_cost > 0:
            diff = total_cost - old_cost
            if diff > 0:
                delta_line = f"📈 比之前增加 ¥{diff:,.0f}"
            elif diff < 0:
                delta_line = f"📉 比之前节省 ¥{-diff:,.0f}"
            else:
                delta_line = "💰 花费基本持平"

    # 主信息
    parts = [
        f"✅ 已根据「{user_modification}」重新规划",
        f"💰 新总花费 ¥{total_cost:,.0f}（预算 ¥{total_budget:,.0f}，结余 ¥{remaining:,.0f}，使用率 {util_pct:.0f}%）",
    ]
    if affected:
        parts.append(f"🔁 重规划了 Day {', '.join(str(x) for x in affected)}")
    if delta_line:
        parts.append(delta_line)
    return "<br>".join(parts)


def _init_state() -> None:
    """初始化 Streamlit session_state。"""
    st.session_state.setdefault("messages", [])
    st.session_state.setdefault("current_plan", None)
    # base_plan 是 agent 生成的原始 plan，方案对比 A/B/C 派生基于它（不被覆盖）
    st.session_state.setdefault("base_plan", None)
    st.session_state.setdefault("planning_done", False)
    st.session_state.setdefault("user_input_draft", "")


# ── Session State 初始化 ───────────────────────────────────────────
_init_state()


# ── 侧边栏 ────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### ⚙️ 配置面板")

    # 从 .env 自动读取的 API Key
    env_key_available = bool(DEEPSEEK_API_KEY)
    if env_key_available:
        masked = DEEPSEEK_API_KEY[:7] + "..." + DEEPSEEK_API_KEY[-4:]
        st.markdown(
            render_card(
                f'<div style="font-size: 13px; color: var(--success); font-weight: 500;">'
                f'✅ API Key 已加载</div>'
                f'<div style="font-family: var(--font-mono); font-size: 12px; '
                f'color: var(--text-3); margin-top: 6px;">{masked}</div>',
                title=None,
            ),
            unsafe_allow_html=True,
        )
    else:
        st.error("❌ 未检测到 .env 中的 DEEPSEEK_API_KEY")

    # 可选：用户覆盖 API Key
    api_key_override = st.text_input(
        "🔑 覆盖 API Key（可选）",
        value="",
        type="password",
        help="如不填则使用 .env 中的 DEEPSEEK_API_KEY",
    )
    api_key_in_use = api_key_override.strip() or DEEPSEEK_API_KEY

    # 模型选择
    model_choice = st.selectbox(
        "🤖 模型",
        options=["deepseek-chat", "deepseek-reasoner"],
        index=0,
        help="deepseek-reasoner 推理更慢但更准",
    )

    st.divider()

    # 当前会话状态
    st.markdown("### 📊 状态")
    agent_status = "就绪" if st.session_state.get("agent_ready") else "未初始化"
    plan_status = (
        "已生成" if st.session_state.get("current_plan") is not None
        else "待生成"
    )
    st.markdown(
        f'<div style="display: flex; align-items: center; gap: 8px; '
        f'font-size: 13px; color: var(--text-2); margin-bottom: 6px;">'
        f'<span class="ta-status-dot" style="margin: 0;"></span>'
        f'<span><strong>Agent</strong>: {agent_status}</span></div>'
        f'<div style="display: flex; align-items: center; gap: 8px; '
        f'font-size: 13px; color: var(--text-2); margin-bottom: 6px;">'
        f'<span class="ta-status-dot" style="margin: 0; '
        f'background: {"var(--primary-500)" if plan_status == "已生成" else "var(--text-4)"}; '
        f'box-shadow: 0 0 0 4px {"rgba(99, 102, 241, 0.15)" if plan_status == "已生成" else "transparent"};"></span>'
        f'<span><strong>行程</strong>: {plan_status}</span></div>'
        f'<div style="font-size: 13px; color: var(--text-3); margin-top: 6px;">'
        f'对话轮数 · {len(st.session_state.messages) // 2}</div>',
        unsafe_allow_html=True,
    )

    st.divider()

    # ── 偏好画像（v3） ──
    if st.session_state.current_plan:
        from src.ui.preference_view import render_preference_profile
        with st.container():
            render_preference_profile(st.session_state.current_plan)

    # 重置按钮
    if st.button("🔄 重置所有状态", use_container_width=True):
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        st.cache_resource.clear()
        st.rerun()

    # ── 历史行程（v3 新增） ──
    from src.ui.history import list_plans, load_plan, delete_plan, format_time_ago, count_plans
    history_count = count_plans()
    if history_count > 0:
        st.divider()
        st.markdown(f"### 📚 历史行程 · {history_count}")
        plans = list_plans(limit=8)
        for p in plans:
            label = (
                f"{p['destination']} · {p['duration']}天 · "
                f"¥{p['total_cost']:,.0f}"
            )
            ago = format_time_ago(p["created_at"])
            cols = st.columns([4, 1])
            with cols[0]:
                if st.button(
                    f"📂 {label}",
                    key=f"load_{p['id']}",
                    use_container_width=True,
                    help=f"{ago} · 点击加载",
                ):
                    loaded = load_plan(p["id"])
                    if loaded:
                        st.session_state.current_plan = loaded
                        st.session_state.base_plan = loaded
                        st.session_state.planning_done = True
                        st.session_state.last_user_request = p.get("request", "")
                        st.toast(f"✅ 已加载：{label}", icon="📂")
                        st.rerun()
            with cols[1]:
                if st.button(
                    "🗑️",
                    key=f"del_{p['id']}",
                    help="删除",
                    use_container_width=True,
                ):
                    delete_plan(p["id"])
                    st.rerun()

    st.divider()
    st.caption("💡 第一次输入需求会自动初始化 Agent")


# ── 顶部 Header ──────────────────────────────────────────────────
st.markdown(render_header(), unsafe_allow_html=True)


# ── Hero 区域：仅标语（去掉右侧飞机舷窗图片）─────────────────────────

# 改为单列占满，标语居中显示
hero_left = st.columns([1], gap="medium")[0]

with hero_left:
    st.markdown(
        '<div class="ta-hero-text" style="text-align: center; padding: 16px 0 8px;">'
        '<h1 style="margin: 0 0 8px; font-size: 32px; line-height: 1.15;">智能差旅规划</h1>'
        '<p style="color: var(--text-3); font-size: 15px; margin: 0; '
        'font-weight: 500; line-height: 1.6;">'
        '多 Agent 协作 · ReAct 推理<br/>'
        '<span style="color: var(--primary-600);">让旅行规划更专业</span>'
        '</p>'
        '</div>',
        unsafe_allow_html=True,
    )

# ── 多 Agent 拓扑图（v3） ──
from src.ui.topology import render_topology
with st.expander("🧬 多 Agent 协作架构 · 点击展开/收起", expanded=False):
    render_topology()

# 状态横幅
if not env_key_available and not api_key_override:
    st.error(
        "⚠️ **未配置 API Key**\n\n"
        "请在 `项目根目录/.env` 文件中配置 `DEEPSEEK_API_KEY`，或在左侧输入。"
    )
else:
    api_source = "用户输入" if api_key_override else ".env 自动加载"
    st.markdown(
        render_status_banner(
            f'Agent 已就绪 · 模型 <code>{model_choice}</code> · '
            f'API Key 来源 = {api_source}'
        ),
        unsafe_allow_html=True,
    )


# ── Agent 自动初始化 ─────────────────────────────────────────────
if api_key_in_use and not st.session_state.get("agent_ready", False):
    try:
        with st.spinner("🚀 正在初始化 Agent ..."):
            agent = _init_agent(api_key_in_use, DEEPSEEK_BASE_URL, model_choice)
        st.session_state.agent = agent
        st.session_state.agent_ready = True
        st.session_state.api_key_in_use = api_key_in_use
        st.session_state.model_in_use = model_choice
        st.toast(f"✅ Agent 已就绪（模型: {model_choice}）", icon="🤖")
    except Exception as e:
        st.error(f"❌ Agent 初始化失败: {e}")
        st.session_state.agent_ready = False

elif api_key_in_use and st.session_state.get("agent_ready", False):
    if (
        st.session_state.get("api_key_in_use") != api_key_in_use
        or st.session_state.get("model_in_use") != model_choice
    ):
        st.cache_resource.clear()
        st.session_state.agent_ready = False
        st.rerun()


# ── 选项卡 ──────────────────────────────────────────────────────
tab_plan, tab_detail, tab_trace = st.tabs(
    ["📝 新规划", "📋 行程详情", "🧠 推理链路"]
)


# ============================================================
# Tab 1: 新规划
# ============================================================
with tab_plan:
    # ── 灵感模式（v4）──
    from src.ui.inspiration_view import render_inspiration_view
    render_inspiration_view()

    st.markdown(
        '<div style="margin: 24px 0 16px; height: 1px; '
        'background: linear-gradient(90deg, transparent, '
        'var(--border), transparent);"></div>',
        unsafe_allow_html=True,
    )

    # ── 输入卡片 ──
    st.markdown(render_section_title("🎯 告诉我你的旅行计划"))

    user_input = st.text_area(
        "旅行需求",
        value=st.session_state.get("user_input_draft", ""),
        placeholder=(
            "例如：帮我规划7月15日到7月20日去云南旅行，"
            "总预算8000元，从北京出发，喜欢自然风光，不吃辣"
        ),
        height=130,
        label_visibility="collapsed",
        key="user_input_widget",
    )
    # 注意：user_input_widget 的值已自动同步到 st.session_state.user_input_widget
    # 这里只维护 draft（外部预设值），避免 widget 冲突

    # 字数提示
    if user_input:
        st.markdown(
            f'<div style="text-align: right; font-size: 11px; '
            f'color: var(--text-3); margin-top: -8px; margin-bottom: 12px;">'
            f'{len(user_input)} / 500</div>',
            unsafe_allow_html=True,
        )

    # 建议芯片（4 个精选模板）
    from src.data.example_requests import get_examples

    st.markdown(render_section_title("🎯 试试这些场景", hint="点击自动填入"))
    examples = get_examples()
    chip_cols = st.columns(len(examples), gap="small")
    for col, ex in zip(chip_cols, examples):
        with col:
            if st.button(
                f"{ex['icon']} {ex['short']}",
                key=f"chip_{ex['short']}",
                use_container_width=True,
                help=ex["text"],
            ):
                st.session_state.user_input_draft = ex["text"]
                st.rerun()

    # 按钮行
    st.markdown('<div style="height: 8px;"></div>', unsafe_allow_html=True)
    col1, col2, col3 = st.columns([1, 1, 3])
    with col1:
        submitted = st.button(
            "🚀 开始规划", type="primary", use_container_width=True
        )
    with col2:
        clear_btn = st.button("🗑️ 清空", use_container_width=True)

    if clear_btn:
        st.session_state.messages = []
        st.session_state.current_plan = None
        st.session_state.base_plan = None
        st.session_state.planning_done = False
        st.session_state.user_input_draft = ""
        # 同时清掉 variants 缓存，下次生成新 plan 时重新派生
        for k in ("current_variants", "variant_base_id", "current_variant"):
            st.session_state.pop(k, None)
        st.rerun()

    if submitted and user_input:
        if not st.session_state.get("agent_ready", False):
            st.warning("⚠️ 请先配置 API Key 并等待 Agent 初始化完成")
        else:
            # ── 流式面板：先占位，规划完后逐条播放 ReAct 步骤 ──
            progress_placeholder = st.empty()
            stream_placeholder = st.empty()

            with progress_placeholder.container():
                with st.status(
                    "🧠 Agent 正在思考中 ...", expanded=True, state="running"
                ) as status_box:
                    st.write("⏳ 提取偏好 · 分配预算 · 多日 ReAct 推理（首次约 10–30 秒）")

            try:
                # 真实规划（阻塞）
                start_time = time.time()
                plan = st.session_state.agent.plan(user_input)
                elapsed = time.time() - start_time

                # ── 流式回放 ReAct 步骤（0.2-0.5s/条）──────────
                all_traces = []
                for day_plan in plan.get("itinerary", []):
                    for entry in day_plan.get("react_trace", []):
                        all_traces.append((day_plan.get("day", 0), entry))

                if all_traces:
                    progress_placeholder.empty()
                    with stream_placeholder.container():
                        st.markdown(
            render_section_title(
                                "🧠 推理回放",
                                hint=f"共 {len(all_traces)} 步 · {elapsed:.1f}s",
                            ),
                        )
                        # 单一可滚动容器：累积 HTML，逐条追加
                        stream_box = st.empty()
                        accumulated_html = ""
                        for i, (day, entry) in enumerate(all_traces):
                            step_num = i + 1
                            step_block = render_timeline_step(
                                step_num=step_num,
                                thought=entry.get("thought", ""),
                                action=entry.get("action", ""),
                                observation=entry.get("observation", ""),
                            )
                            accumulated_html += step_block
                            # 自然节奏 0.2-0.5s / 步（按内容长度动态调整）
                            delay = 0.2 if len(entry.get("thought", "")) < 50 else 0.4
                            stream_box.markdown(
                                f'<div class="ta-trace-stream">{accumulated_html}</div>',
                                unsafe_allow_html=True,
                            )
                            time.sleep(delay)
                        st.success(
                            f"✅ 推理完成 · 共 {len(all_traces)} 步 · "
                            f"总耗时 {elapsed:.1f}s"
                        )
                else:
                    progress_placeholder.empty()

                st.session_state.current_plan = plan
                st.session_state.base_plan = plan
                st.session_state.planning_done = True
                st.session_state.last_user_request = user_input

                # 保存到历史（v3）
                try:
                    from src.ui.history import save_plan
                    save_plan(plan, user_input)
                except Exception:
                    pass  # 历史保存失败不影响主流程
                st.session_state.messages.append({
                    "role": "user",
                    "content": user_input,
                    "timestamp": datetime.now().strftime("%H:%M:%S"),
                })
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": (
                        f"✅ 规划完成！耗时 {elapsed:.1f}s，"
                        f"总花费 ¥{plan.get('total_cost', 0):.0f}"
                    ),
                    "timestamp": datetime.now().strftime("%H:%M:%S"),
                })
                st.toast(
                    f"✅ 规划完成！耗时 {elapsed:.1f}s",
                    icon="🎉",
                )
                st.info(
                    f"✅ 规划完成！耗时 **{elapsed:.1f}s** — "
                    f"切到「📋 行程详情」或「🧠 推理链路」查看结果"
                )
            except Exception as e:
                progress_placeholder.empty()
                stream_placeholder.empty()
                st.error(f"❌ 规划失败: {e}")
                with st.expander("查看错误详情"):
                    st.exception(e)

    # ── 对话历史 ──
    if st.session_state.messages:
        st.markdown(render_section_title("💬 对话历史", hint=f"{len(st.session_state.messages) // 2} 轮"))
        chat_html = ""
        for msg in st.session_state.messages[-6:]:  # 只显示最近 6 条
            chat_html += render_chat_bubble(
                role=msg["role"],
                name="你" if msg["role"] == "user" else "TravelAgent",
                time=msg.get("timestamp", ""),
                content=msg["content"].replace("\n", "<br>"),
            )
        st.markdown(chat_html, unsafe_allow_html=True)


# ============================================================
# Tab 2: 行程详情
# ============================================================
with tab_detail:
    if not st.session_state.current_plan:
        st.markdown(
            render_card(
                '<div style="text-align: center; padding: 40px 20px; '
                'color: var(--text-3);">'
                '<div style="font-size: 36px; margin-bottom: 12px;">🗺️</div>'
                '<div style="font-size: 15px; font-weight: 500; '
                'color: var(--text-2);">暂无行程规划结果</div>'
                '<div style="font-size: 13px; margin-top: 8px;">'
                '请先在「📝 新规划」中输入需求，'
                '等待 Agent 规划完成后切回此标签页查看。</div>'
                '</div>'
            ),
            unsafe_allow_html=True,
        )
    else:
        plan = st.session_state.current_plan
        itinerary = plan.get("itinerary", [])
        budget_summary = plan.get("budget_summary", {})
        constraint_check = plan.get("constraint_check", {})

        # 一致性修复：若 segmented control 选了 A/C 但 current_plan 仍是
        # base_plan（即切档被漏触发），此处把 current_plan 切到对应 variant，
        # 保证概览/行程数字与选中档位一致
        cv = st.session_state.get("current_variant")
        variants_cached = st.session_state.get("current_variants")
        if (
            cv and cv != "B"
            and variants_cached
            and st.session_state.get("variant_base_id")
                == id(st.session_state.get("base_plan"))
            and st.session_state.current_plan is st.session_state.get("base_plan")
        ):
            st.session_state.current_plan = variants_cached[cv]
            plan = st.session_state.current_plan
            itinerary = plan.get("itinerary", [])
            budget_summary = plan.get("budget_summary", {})

        # ── 详情页头：标题 + 导出按钮（右对齐） ──
        hdr_l, hdr_r = st.columns([5, 1])
        with hdr_l:
            st.markdown(
                '<h2 style="margin: 0 0 16px; font-size: 22px;">📋 行程详情</h2>',
                unsafe_allow_html=True,
            )
        with hdr_r:
            from src.ui.export import render_plan_html
            html_str = render_plan_html(
                plan,
                request_text=st.session_state.get("last_user_request", ""),
            )
            file_name = (
                f"行程单_{plan.get('destination', 'trip')}_"
                f"{datetime.now().strftime('%Y%m%d')}.html"
            )
            st.download_button(
                label="📥 导出 HTML",
                data=html_str,
                file_name=file_name,
                mime="text/html",
                use_container_width=True,
                help="下载后用浏览器打开，Ctrl+P 可另存为 PDF",
            )

        # ── 概览指标 ──
        total_budget = budget_summary.get("total_budget", 0)
        total_cost = plan.get("total_cost", 0)
        remaining = total_budget - total_cost
        util = budget_summary.get("utilization_pct", 0)

        st.markdown(
            render_card(
                render_metric_grid([
                    {
                        "label": "旅行天数",
                        "value": f"{len(itinerary)} 天",
                        "delta": f"{itinerary[0].get('date', '')} → {itinerary[-1].get('date', '')}"
                                  if itinerary else "",
                    },
                    {
                        "label": "总花费",
                        "value": f"¥{total_cost:,.0f}",
                        "delta": f"比预算节省 ¥{remaining:,.0f}" if remaining > 0
                                  else f"超支 ¥{-remaining:,.0f}",
                        "color": "primary",
                    },
                    {
                        "label": "预算余额",
                        "value": f"¥{remaining:,.0f}",
                        "delta": f"{(remaining / total_budget * 100) if total_budget else 0:.1f}% 结余",
                        "color": "success" if remaining > 0 else "default",
                    },
                    {
                        "label": "预算使用率",
                        "value": f"{util:.1f}%",
                        "delta": "健康区间" if 70 <= util <= 95 else "建议调整",
                    },
                ]),
                title="📊 行程概览",
                tag="实时计算",
            ),
            unsafe_allow_html=True,
        )

        # ── 天气条（v4） ──
        from src.ui.weather_view import render_weather_bar, render_currency_toggle
        render_weather_bar(plan)

        # ── 多方案 A/B/C（v4） ──
        # 基于 base_plan 派生（不是基于当前显示的 plan），
        # 这样切档后 3 个变体保持稳定。
        from src.ui.variants import derive_all, compare_table
        base_plan = st.session_state.get("base_plan") or plan
        if "current_variants" not in st.session_state or \
                st.session_state.get("variant_base_id") != id(base_plan):
            st.session_state.current_variants = derive_all(base_plan)
            st.session_state.variant_base_id = id(base_plan)
            # 新派生时默认选中 B（平衡派 = 原版）
            st.session_state.current_variant = "B"
        variants = st.session_state.current_variants

        st.markdown(render_section_title("🎨 方案对比",
                hint="A 舒适 / B 平衡 / C 经济",))

        # segmented control 选当前展示的方案
        sel = st.segmented_control(
            "当前方案",
            options=["A", "B", "C"],
            default=st.session_state.get("current_variant", "B"),
            format_func=lambda x: {"A": "💎 A 舒适",
                                   "B": "⚖️ B 平衡",
                                   "C": "💰 C 经济"}.get(x, x),
            label_visibility="collapsed",
            key="variant_selector",
        ) if hasattr(st, "segmented_control") else st.radio(
            "方案", ["A", "B", "C"],
            index=["A", "B", "C"].index(
                st.session_state.get("current_variant", "B")),
            horizontal=True,
            label_visibility="collapsed",
        )

        if sel and sel != st.session_state.get("current_variant"):
            st.session_state.current_variant = sel
            # 只切换显示的 plan，不再覆盖 base_plan，
            # 避免下次渲染时基于已缩放的 plan 重派生变体
            st.session_state.current_plan = variants[sel]
            st.rerun()

        # 对比表
        st.markdown(compare_table(variants), unsafe_allow_html=True)

        # ── 地图视图 ──
        from src.ui.map_view import render_map_view
        from src.ui.amap_view import render_amap_view, get_amap_key

        st.markdown(render_section_title("🗺️ 行程地图", hint=f"{len(itinerary)} 天"))

        # 地图 provider 切换（v4）
        amap_key = get_amap_key()
        if amap_key:
            provider = st.radio(
                "地图服务",
                ["plotly", "amap"],
                format_func=lambda x: (
                    "🗺 高德地图（精确）" if x == "amap"
                    else "🌐 Plotly（备用）"
                ),
                horizontal=True,
                label_visibility="collapsed",
                key="map_provider",
            )
        else:
            provider = "plotly"

        try:
            if provider == "amap" and amap_key:
                render_amap_view(plan)
            else:
                render_map_view(plan)
        except Exception as _e:
            st.caption(f"地图加载失败: {_e}")

        # ── 每日行程 ──
        st.markdown(
            render_section_title(
                "📅 每日行程",
                hint=f"{len(itinerary)} 天",
            ),
        )

        for day_plan in itinerary:
            day_num = day_plan.get("day", 0)
            date = day_plan.get("date", "")
            total_days = len(itinerary)
            travelers = int(plan.get("preferences", {}).get("travelers", 1) or 1)
            transport = day_plan.get("transport", {}) or {}
            hotel = day_plan.get("hotel", {}) or {}
            morning = day_plan.get("morning", {}) or {}
            afternoon = day_plan.get("afternoon", {}) or {}
            meals = day_plan.get("meals", {}) or {}

            # 交通：去程 + 回程
            transport_cost = (
                transport.get("outbound", {}).get("price", 0) +
                transport.get("inbound", {}).get("price", 0)
            )
            # 最后一天退房不算酒店成本
            hotel_cost = 0 if day_num == total_days else hotel.get("price", 0)
            # 景点 × travelers
            attraction_cost = (
                morning.get("attraction", {}).get("ticket_price", 0) +
                afternoon.get("attraction", {}).get("ticket_price", 0)
            ) * travelers
            # 餐食 × travelers
            meal_cost = sum(
                m.get("price_per_person", 0) for m in meals.values() if m
            ) * travelers

            day_cost = transport_cost + hotel_cost + attraction_cost + meal_cost
            title = day_plan.get("title") or day_plan.get("theme") or f"第 {day_num} 天"

            # ── 左栏：交通 + 住宿 ──
            left_sections = ""

            transport = day_plan.get("transport", {})

            def _render_one_transport(slot_key: str, slot_label: str) -> str:
                """渲染一个交通槽位（outbound / inbound）。"""
                t = transport.get(slot_key, {})
                if not t:
                    return ""
                if t.get("train_no"):
                    return render_day_section(
                        "🚄", slot_label,
                        render_item(
                            f"{t.get('train_no', '')} {t.get('train_type', '')}",
                            [
                                {"text": t.get("route", "高铁"), "variant": "default"},
                                {"text": f"¥{t.get('price', 0):.0f}", "variant": "price"},
                            ],
                        ),
                        icon_bg="transport",
                    )
                if t.get("flight_no"):
                    return render_day_section(
                        "✈️", slot_label,
                        render_item(
                            f"{t.get('flight_no', '')} {t.get('airline', '')}",
                            [
                                {"text": t.get("route", ""), "variant": "default"},
                                {"text": f"¥{t.get('price', 0):.0f}", "variant": "price"},
                            ],
                        ),
                        icon_bg="transport",
                    )
                return ""

            # 分别渲染去程 / 回程（最后一天不会去程；第一天不会回程）
            if transport.get("outbound"):
                left_sections += _render_one_transport("outbound", "去程交通")
            if transport.get("inbound"):
                left_sections += _render_one_transport("inbound", "回程交通")

            hotel = day_plan.get("hotel", {})
            if hotel:
                left_sections += render_day_section(
                    "🏨", "住宿",
                    render_item(
                        hotel.get("name", "未知"),
                        [
                            {"text": f"{hotel.get('star', '')} 星", "variant": "star"},
                            {"text": hotel.get("location", ""), "variant": "default"},
                            {"text": f"¥{hotel.get('price', 0):.0f}/晚", "variant": "price"},
                        ],
                    ),
                    icon_bg="hotel",
                )

            # ── 右栏：景点 + 餐食 ──
            right_sections = ""

            # —— 兜底：景点名为空时用 "{城市}景点待规划"，避免显示字面量"著名景点"
            dest = plan.get("preferences", {}).get("destination", "") or ""

            def _attraction_name(a: dict[str, Any]) -> str:
                n = (a.get("name") or "").strip()
                if n and n != "著名景点":
                    return n
                # 从 attraction 里找 city，否则用目的地
                ac = (a.get("city") or dest or "该城市").strip()
                return f"{ac}景点待规划"

            morning = day_plan.get("morning", {})
            if morning.get("attraction"):
                a = morning["attraction"]
                right_sections += render_day_section(
                    "🌅", "上午",
                    render_item(
                        _attraction_name(a),
                        [
                            {"text": f"⭐ {a.get('rating', '')}", "variant": "rating"},
                            {"text": f"¥{a.get('ticket_price', 0):.0f}" if a.get("ticket_price", 0) > 0 else "免费", "variant": "price"},
                            {"text": a.get("duration", ""), "variant": "default"},
                        ],
                    ),
                    icon_bg="morning",
                )

            afternoon = day_plan.get("afternoon", {})
            if afternoon.get("attraction"):
                a = afternoon["attraction"]
                right_sections += render_day_section(
                    "🌇", "下午",
                    render_item(
                        _attraction_name(a),
                        [
                            {"text": f"⭐ {a.get('rating', '')}", "variant": "rating"},
                            {"text": f"¥{a.get('ticket_price', 0):.0f}" if a.get("ticket_price", 0) > 0 else "免费", "variant": "price"},
                            {"text": a.get("duration", ""), "variant": "default"},
                        ],
                    ),
                    icon_bg="afternoon",
                )

            # 餐食
            meals = day_plan.get("meals", {})
            meal_items = []
            for meal_name, meal in meals.items():
                if meal and isinstance(meal, dict):
                    meal_items.append(
                        f'<div style="padding: 4px 0;">'
                        f'<span style="font-weight: 500; color: var(--text-2); '
                        f'font-size: 12px;">{meal_name}</span> · '
                        f'{meal.get("name", "")} '
                        f'<span style="color: var(--text-3);">· {meal.get("cuisine", "")}</span> '
                        f'<span class="ta-pill ta-pill-price">¥{meal.get("price_per_person", 0):.0f}</span>'
                        f'</div>'
                    )
            if meal_items:
                right_sections += render_day_section(
                    "🍽️", "餐食",
                    "".join(meal_items),
                    icon_bg="meal",
                )

            # 渲染 day card
            st.markdown(
                render_day_card(
                    day_num=day_num,
                    title=title,
                    date=date,
                    cost=f"¥{day_cost:,.0f}",
                    left_col_html=left_sections or '<div style="color: var(--text-3); font-size: 13px;">无交通/住宿安排</div>',
                    right_col_html=right_sections or '<div style="color: var(--text-3); font-size: 13px;">无景点/餐食安排</div>',
                ),
                unsafe_allow_html=True,
            )

        # ── 约束评分卡 ──
        constraints = [
            ("预算", constraint_check.get("budget_ok", False)),
            ("饮食", constraint_check.get("dietary_ok", False)),
            ("酒店", constraint_check.get("hotel_star_ok", False)),
            ("交通", constraint_check.get("transport_ok", False)),
        ]

        st.markdown(render_section_title("🔍 约束评分"))

        # 计算等级
        passed_count = sum(1 for _, ok in constraints if ok)
        total_count = len(constraints)
        score_pct = (passed_count / total_count * 100) if total_count else 0
        if passed_count == total_count and not constraint_check.get("warnings"):
            grade = "A+"
            score = 100
        elif passed_count == total_count:
            grade = "A"
            score = 92
        elif passed_count >= total_count - 1:
            grade = "B"
            score = 78
        else:
            grade = "C"
            score = 55

        score_detail = []
        for name, ok in constraints:
            label = {
                "预算": ("预算未超支", "预算超支"),
                "饮食": ("饮食合规", "含禁忌项"),
                "酒店": ("星级符合", "星级不足"),
                "交通": ("交通合规", "交通不合规"),
            }.get(name, ("OK", "FAIL"))
            score_detail.append({
                "name": name,
                "ok": ok,
                "note": label[0] if ok else label[1],
            })

        st.markdown(
            render_score_card(
                grade=grade,
                score=score,
                passed=passed_count,
                total=total_count,
                warnings_count=len(constraint_check.get("warnings", [])),
                detail=score_detail,
            ),
            unsafe_allow_html=True,
        )

        warnings = constraint_check.get("warnings", [])
        if warnings:
            with st.expander(f"⚠️ 查看 {len(warnings)} 条警告"):
                for w in warnings:
                    st.warning(w)

        # ── 预算仪表盘（Dashboard） ────────────────────────────
        render_currency_toggle(plan)
        st.markdown(render_section_title("💰 预算仪表盘"))
        render_budget_dashboard(plan)

        # ── 聊天式微调（v3） ────────────────────────────
        st.markdown(render_section_title("💬 微调对话",
                hint="Agent 会基于当前行程增量调整",))

        from src.ui.components import render_chat_bubble
        # 初始化调整消息历史
        if "adjust_messages" not in st.session_state:
            st.session_state.adjust_messages = []

        # 显示历史
        if st.session_state.adjust_messages:
            chat_html = ""
            for msg in st.session_state.adjust_messages[-8:]:
                chat_html += render_chat_bubble(
                    role=msg["role"],
                    name="你" if msg["role"] == "user" else "TravelAgent",
                    time=msg.get("time", ""),
                    content=msg["content"].replace("\n", "<br>"),
                )
            st.markdown(chat_html, unsafe_allow_html=True)

        # 输入区 + 快捷指令
        st.markdown(
            '<div style="font-size: 11px; color: var(--text-3); '
            'margin: 8px 0 6px;">⚡ 快捷指令：</div>',
            unsafe_allow_html=True,
        )
        quick_cmds = [
            "💸 改便宜点",
            "⭐ 酒店升 5 星",
            "🏛️ 加个文化景点",
            "🍜 换家川菜馆",
        ]
        qc_cols = st.columns(len(quick_cmds), gap="small")
        for col, cmd in zip(qc_cols, quick_cmds):
            with col:
                if st.button(
                    cmd, key=f"qc_{cmd}", use_container_width=True
                ):
                    st.session_state.adjust_input = cmd[2:]  # 去 emoji
                    st.rerun()

        # 输入框
        user_adjust = st.text_input(
            "调整需求",
            value=st.session_state.get("adjust_input", ""),
            placeholder=(
                "例：把第 3 天的酒店换成更便宜的；"
                "加一个西湖游船；总预算降到 10000"
            ),
            key="adjust_input_widget",
            label_visibility="collapsed",
        )

        col_a, col_b, _ = st.columns([1, 1, 4])
        with col_a:
            submit_adjust = st.button(
                "🔄 调整", type="primary", use_container_width=True
            )
        with col_b:
            if st.button("🗑️ 清空", key="clear_adjust",
                         use_container_width=True):
                st.session_state.adjust_messages = []
                st.rerun()

        if submit_adjust and user_adjust:
            if not st.session_state.get("agent_ready"):
                st.warning("⚠️ 请先在「📝 新规划」初始化 Agent")
            else:
                ts = datetime.now().strftime("%H:%M:%S")
                st.session_state.adjust_messages.append({
                    "role": "user",
                    "content": user_adjust,
                    "time": ts,
                })
                with st.spinner("🧠 Agent 正在重新规划 ..."):
                    try:
                        # 方案 1.4 修复：先保存旧 plan，传给 _build_adjust_note 计算差额
                        # —— 调整后再替换 session_state.current_plan
                        from src.budget_agent import BudgetAgent
                        old_plan = st.session_state.current_plan
                        _bs = old_plan.get("budget_summary", {}) or {}
                        _bs_total = float(_bs.get("total_budget", 0) or 0)
                        if _bs_total <= 0:
                            _bs_total = float(
                                old_plan.get("preferences", {}).get("total_budget", 5000) or 5000
                            )
                        _budget = BudgetAgent(total_budget=_bs_total)
                        _budget.allocate()
                        for _cat, _info in (_bs.get("category_details") or {}).items():
                            _spent_v = float((_info or {}).get("spent", 0) or 0)
                            if _spent_v > 0:
                                _budget.record(_cat, _spent_v)

                        new_plan = st.session_state.agent.adjust_plan(
                            current_plan=old_plan,
                            user_modification=user_adjust,
                            prefs=old_plan.get("preferences", {}),
                            budget=_budget,
                        )
                        st.session_state.current_plan = new_plan
                        # 调整后视作新基线：清空旧 variants，强制下次重新派生
                        st.session_state.base_plan = new_plan
                        st.session_state.pop("current_variants", None)
                        st.session_state.pop("variant_base_id", None)
                        diff_note = _build_adjust_note(
                            user_adjust, new_plan, current_plan=old_plan,
                        )
                        st.session_state.adjust_messages.append({
                            "role": "assistant",
                            "content": diff_note,
                            "time": datetime.now().strftime("%H:%M:%S"),
                        })
                        # 保存到历史
                        try:
                            from src.ui.history import save_plan
                            save_plan(new_plan, user_adjust)
                        except Exception:
                            pass
                        st.rerun()
                    except Exception as e:
                        st.session_state.adjust_messages.append({
                            "role": "assistant",
                            "content": f"❌ 调整失败: {e}",
                            "time": datetime.now().strftime("%H:%M:%S"),
                        })
                        st.rerun()


# ============================================================
# Tab 3: 推理链路
# ============================================================
with tab_trace:
    if not st.session_state.current_plan:
        st.markdown(
            render_card(
                '<div style="text-align: center; padding: 40px 20px; '
                'color: var(--text-3);">'
                '<div style="font-size: 36px; margin-bottom: 12px;">🧠</div>'
                '<div style="font-size: 15px; font-weight: 500; '
                'color: var(--text-2);">暂无推理链路记录</div>'
                '<div style="font-size: 13px; margin-top: 8px;">'
                '请先在「📝 新规划」生成一次行程，'
                '然后切回此标签页查看 ReAct 推理过程。</div>'
                '</div>'
            ),
            unsafe_allow_html=True,
        )
    else:
        itinerary = st.session_state.current_plan.get("itinerary", [])

        for day_plan in itinerary:
            day_num = day_plan.get("day", 0)
            trace = day_plan.get("react_trace", [])

            st.markdown(
            render_section_title(
                    f"🧠 第 {day_num} 天推理链路",
                    hint=f"{len(trace)} 步" if trace else "无推理记录",
                ),
            )

            if not trace:
                st.markdown(
                    render_card(
                        '<div style="text-align: center; color: var(--text-3); '
                        'font-size: 13px; padding: 16px;">（无推理链路记录）</div>'
                    ),
                    unsafe_allow_html=True,
                )
            else:
                timeline_html = '<div class="ta-timeline">'
                for i, entry in enumerate(trace):
                    step_num = entry.get("step", i + 1)
                    thought = entry.get("thought", "")
                    action = entry.get("action", "")
                    obs = entry.get("observation", "")
                    timeline_html += render_timeline_step(
                        step_num=step_num,
                        thought=thought,
                        action=action,
                        observation=obs,
                    )
                timeline_html += "</div>"
                st.markdown(render_card(timeline_html), unsafe_allow_html=True)


# ── 预算图表（保留在侧边栏作为快速浏览）─────────────────────────────────────
# 完整预算仪表盘在「行程详情」页，这里只放一个紧凑的进度条
if st.session_state.current_plan:
    budget_summary = st.session_state.current_plan.get("budget_summary", {})
    total = budget_summary.get("total_budget", 0)
    spent = budget_summary.get("total_spent", 0)
    if total > 0:
        with st.sidebar:
            st.divider()
            st.markdown("### 📊 预算速览")
            util_pct = (spent / total * 100) if total else 0
            is_over = spent > total
            color = "var(--error)" if is_over else ("var(--warning)" if util_pct > 90 else "var(--primary-500)")
            st.markdown(
                f'<div style="font-size: 13px; color: var(--text-2); '
                f'margin-bottom: 6px;">'
                f'已用 <strong style="color: {color};">¥{spent:,.0f}</strong> '
                f'/ ¥{total:,.0f}'
                f'<span style="float: right; color: {color}; '
                f'font-weight: 600;">{util_pct:.0f}%</span></div>'
                f'{render_progress(min(util_pct, 100), "over" if is_over else ("warn" if util_pct > 90 else "ok"))}'
                f'<div style="font-size: 11px; color: var(--text-3); '
                f'margin-top: 6px;">详见「行程详情」页 → 预算仪表盘</div>',
                unsafe_allow_html=True,
            )
