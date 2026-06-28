"""全局 CSS 样式常量。

设计原则（参考 Linear / Stripe Dashboard / Cloudflare 仪表盘）：
- 干净专业，白底为主，强调内容本身
- 卡片化布局：白底 + 12px 圆角 + 淡阴影
- 克制配色：靛蓝主色 + 中性灰阶 + 1 个点缀色（emerald）
- 充足留白：降低信息密度，拉高呼吸感

用法（在 web_ui.py 中）：
    from src.ui.styles import GLOBAL_CSS
    st.markdown(GLOBAL_CSS, unsafe_allow_html=True)
"""

# Inter 字体 + 全局变量 + 组件样式
GLOBAL_CSS = """
<style>
/* ============================================================
 * 字体加载：Inter（主字体）+ JetBrains Mono（数字/代码）
 * ============================================================ */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

/* ============================================================
 * 设计令牌（CSS 变量）
 * ============================================================ */
:root {
    --primary-50:  #EEF2FF;
    --primary-100: #E0E7FF;
    --primary-500: #6366F1;
    --primary-600: #4F46E5;
    --primary-700: #4338CA;

    --success: #10B981;
    --success-50: #ECFDF5;
    --warning: #F59E0B;
    --warning-50: #FFFBEB;
    --error: #EF4444;
    --error-50: #FEF2F2;

    --bg: #FAFBFC;
    --surface: #FFFFFF;
    --surface-2: #F9FAFB;

    --text-1: #111827;
    --text-2: #374151;
    --text-3: #6B7280;
    --text-4: #9CA3AF;

    --border: #E5E7EB;
    --border-strong: #D1D5DB;

    --radius: 12px;
    --radius-sm: 8px;

    --shadow-sm: 0 1px 2px rgba(16, 24, 40, 0.04);
    --shadow-md: 0 1px 3px rgba(16, 24, 40, 0.06), 0 1px 2px rgba(16, 24, 40, 0.04);
    --shadow-lg: 0 4px 8px -2px rgba(16, 24, 40, 0.06), 0 2px 4px -2px rgba(16, 24, 40, 0.04);

    --font-sans: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    --font-mono: 'JetBrains Mono', 'SF Mono', Menlo, monospace;
}

/* ============================================================
 * 全局基础
 * ============================================================ */
html, body, [class*="css"] {
    font-family: var(--font-sans) !important;
    -webkit-font-smoothing: antialiased;
}

.stApp {
    background: var(--bg) !important;
}

.block-container {
    padding-top: 1.5rem;
    padding-bottom: 3rem;
    max-width: 1280px;
}

/* 全局等宽数字（用于预算/价格/时间） */
.tabular-nums, .metric-value {
    font-feature-settings: 'tnum' 1;
}

/* ============================================================
 * 标题层级
 * ============================================================ */
h1, h2, h3, h4 {
    color: var(--text-1) !important;
    letter-spacing: -0.02em !important;
    font-weight: 700 !important;
}

h1 { font-size: 28px !important; line-height: 1.2 !important; }
h2 { font-size: 20px !important; line-height: 1.3 !important; }
h3 { font-size: 16px !important; line-height: 1.4 !important; }

p, .stMarkdown { color: var(--text-2); }

a { color: var(--primary-600); }

/* ============================================================
 * 卡片组件
 * ============================================================ */
.ta-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 24px;
    margin-bottom: 16px;
    box-shadow: var(--shadow-sm);
    transition: border-color 0.15s ease, box-shadow 0.15s ease;
}

.ta-card-header {
    display: flex;
    align-items: center;
    gap: 10px;
    margin-bottom: 16px;
    padding-bottom: 16px;
    border-bottom: 1px solid var(--border);
}

.ta-card-title {
    font-size: 16px;
    font-weight: 600;
    color: var(--text-1);
    letter-spacing: -0.01em;
    flex: 1;
}

.ta-card-tag {
    font-size: 12px;
    color: var(--text-3);
    padding: 3px 10px;
    background: var(--surface-2);
    border-radius: 999px;
}

/* ============================================================
 * 顶部 Header Bar
 * ============================================================ */
.ta-header {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 12px 20px;
    margin-bottom: 24px;
    box-shadow: var(--shadow-sm);
    display: flex;
    align-items: center;
    justify-content: space-between;
}

.ta-brand {
    display: flex;
    align-items: center;
    gap: 12px;
}

.ta-brand-icon {
    width: 36px;
    height: 36px;
    background: linear-gradient(135deg, var(--primary-500), var(--primary-700));
    border-radius: 10px;
    display: flex;
    align-items: center;
    justify-content: center;
    color: white;
    font-size: 18px;
    box-shadow: 0 2px 4px rgba(99, 102, 241, 0.2);
}

.ta-brand-name {
    font-weight: 700;
    font-size: 16px;
    color: var(--text-1);
    letter-spacing: -0.01em;
}

.ta-brand-tag {
    font-size: 12px;
    color: var(--text-3);
    padding: 2px 8px;
    background: var(--bg);
    border-radius: 999px;
    margin-left: 8px;
}

/* ============================================================
 * Tabs（自定义分段控制器）
 * ============================================================ */
.stTabs [data-baseweb="tab-list"] {
    gap: 4px;
    background: var(--bg);
    padding: 4px;
    border-radius: 10px;
    border-bottom: none;
}

.stTabs [data-baseweb="tab"] {
    background: transparent;
    border-radius: 6px;
    padding: 8px 16px;
    font-size: 13px;
    font-weight: 500;
    color: var(--text-3);
    border: none;
}

.stTabs [data-baseweb="tab"]:hover {
    color: var(--text-2);
}

.stTabs [aria-selected="true"] {
    background: var(--surface) !important;
    color: var(--text-1) !important;
    box-shadow: var(--shadow-sm);
}

.stTabs [data-baseweb="tab-highlight"] { display: none; }
.stTabs [data-baseweb="tab-border"] { display: none; }

/* ============================================================
 * 按钮
 * ============================================================ */
.stButton > button {
    border-radius: var(--radius-sm) !important;
    font-weight: 500 !important;
    font-size: 14px !important;
    padding: 10px 18px !important;
    transition: all 0.15s ease !important;
    border: 1px solid transparent !important;
}

.stButton > button[kind="primary"] {
    background: var(--primary-500) !important;
    color: white !important;
    box-shadow: 0 1px 2px rgba(99, 102, 241, 0.2) !important;
}

.stButton > button[kind="primary"]:hover {
    background: var(--primary-600) !important;
    transform: translateY(-1px);
    box-shadow: 0 4px 8px rgba(99, 102, 241, 0.25) !important;
}

.stButton > button[kind="secondary"] {
    background: var(--surface) !important;
    color: var(--text-2) !important;
    border-color: var(--border) !important;
}

.stButton > button[kind="secondary"]:hover {
    background: var(--bg) !important;
    color: var(--text-1) !important;
    border-color: var(--border-strong) !important;
}

/* ============================================================
 * 输入框
 * ============================================================ */
.stTextArea textarea,
.stTextInput input {
    border-radius: var(--radius-sm) !important;
    border: 1.5px solid var(--border) !important;
    background: var(--surface) !important;
    font-family: var(--font-sans) !important;
    font-size: 14px !important;
    transition: all 0.15s ease !important;
    padding: 14px 16px !important;
}

.stTextArea textarea:focus,
.stTextInput input:focus {
    border-color: var(--primary-500) !important;
    box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.12) !important;
    outline: none !important;
}

.stTextArea textarea::placeholder,
.stTextInput input::placeholder {
    color: var(--text-3) !important;
}

/* ============================================================
 * Selectbox（下拉框）
 * ============================================================ */
.stSelectbox > div > div {
    border-radius: var(--radius-sm) !important;
    border: 1.5px solid var(--border) !important;
    background: var(--surface) !important;
}

/* ============================================================
 * 侧边栏
 * ============================================================ */
section[data-testid="stSidebar"] {
    background: var(--surface) !important;
    border-right: 1px solid var(--border);
}

section[data-testid="stSidebar"] .block-container {
    padding-top: 2rem;
}

section[data-testid="stSidebar"] h1,
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3 {
    color: var(--text-1) !important;
}

/* ============================================================
 * 状态横幅
 * ============================================================ */
.ta-status-banner {
    display: flex;
    align-items: center;
    gap: 12px;
    background: var(--primary-50);
    border: 1px solid var(--primary-100);
    border-radius: var(--radius);
    padding: 12px 16px;
    margin-bottom: 20px;
    font-size: 13px;
    color: var(--primary-700);
}

.ta-status-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: var(--success);
    box-shadow: 0 0 0 4px rgba(16, 185, 129, 0.15);
    flex-shrink: 0;
}

.ta-status-banner code {
    font-family: var(--font-mono);
    background: rgba(99, 102, 241, 0.08);
    padding: 1px 6px;
    border-radius: 4px;
    font-size: 12px;
}

/* ============================================================
 * 指标卡（metric）
 * ============================================================ */
[data-testid="stMetricValue"] {
    font-size: 26px !important;
    font-weight: 700 !important;
    color: var(--text-1) !important;
    letter-spacing: -0.02em;
    font-feature-settings: 'tnum';
}

[data-testid="stMetricLabel"] {
    font-size: 12px !important;
    color: var(--text-3) !important;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    font-weight: 500 !important;
}

/* ============================================================
 * Expander（折叠面板）
 * ============================================================ */
.streamlit-expanderHeader,
[data-testid="stExpander"] details summary {
    background: var(--surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: var(--radius-sm) !important;
    font-weight: 600 !important;
    font-size: 14px !important;
    color: var(--text-1) !important;
    padding: 14px 18px !important;
    transition: border-color 0.15s ease !important;
}

.streamlit-expanderHeader:hover,
[data-testid="stExpander"] details summary:hover {
    border-color: var(--primary-100) !important;
    background: var(--surface-2) !important;
}

[data-testid="stExpander"] details {
    border: none !important;
}

/* ============================================================
 * Info / Success / Warning / Error 提示框
 * ============================================================ */
.stAlert {
    border-radius: var(--radius-sm) !important;
    border-left-width: 3px !important;
    padding: 12px 16px !important;
}

div[data-testid="stNotification"] {
    border-radius: var(--radius-sm) !important;
}

/* ============================================================
 * Chat message（对话气泡）
 * ============================================================ */
.stChatMessage {
    background: var(--surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: var(--radius-sm) !important;
    padding: 12px 16px !important;
    margin-bottom: 12px !important;
    box-shadow: var(--shadow-sm);
}

/* ============================================================
 * 进度条
 * ============================================================ */
.stProgress > div > div > div > div {
    background: var(--primary-500) !important;
    border-radius: 999px !important;
}

.stProgress > div > div > div {
    background: var(--border) !important;
    border-radius: 999px !important;
}

/* ============================================================
 * DataFrame
 * ============================================================ */
.stDataFrame {
    border-radius: var(--radius-sm);
    overflow: hidden;
    border: 1px solid var(--border);
}

/* ============================================================
 * Divider
 * ============================================================ */
hr {
    margin: 1.25rem 0 !important;
    border-color: var(--border) !important;
}

/* ============================================================
 * Caption / 辅助文字
 * ============================================================ */
.stCaption, [data-testid="stCaptionContainer"] {
    color: var(--text-3) !important;
    font-size: 12px !important;
}

/* ============================================================
 * Spinner 加载动画
 * ============================================================ */
.stSpinner > div {
    border-top-color: var(--primary-500) !important;
}

/* ============================================================
 * Section Title（小节标题）
 * ============================================================ */
.ta-section-title {
    display: flex;
    align-items: baseline;
    gap: 12px;
    font-size: 14px;
    font-weight: 600;
    color: var(--text-1);
    letter-spacing: -0.01em;
    margin: 24px 0 14px;
}

.ta-section-title:first-child {
    margin-top: 0;
}

.ta-section-hint {
    font-size: 12px;
    font-weight: 400;
    color: var(--text-3);
}

/* ============================================================
 * Metric Grid（4 列指标）
 * ============================================================ */
.ta-metric-grid {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 14px;
}

@media (max-width: 900px) {
    .ta-metric-grid {
        grid-template-columns: repeat(2, 1fr);
    }
}

.ta-metric {
    padding: 16px;
    background: var(--surface-2);
    border-radius: var(--radius-sm);
    border: 1px solid var(--border);
}

.ta-metric-label {
    font-size: 12px;
    color: var(--text-3);
    text-transform: uppercase;
    letter-spacing: 0.05em;
    font-weight: 500;
    margin-bottom: 8px;
}

.ta-metric-value {
    font-size: 26px;
    font-weight: 700;
    color: var(--text-1);
    line-height: 1.1;
    font-feature-settings: 'tnum';
    letter-spacing: -0.02em;
}

.ta-metric-value.primary { color: var(--primary-600); }
.ta-metric-value.success { color: var(--success); }

.ta-metric-delta {
    margin-top: 6px;
    font-size: 11px;
    color: var(--text-3);
}

/* ============================================================
 * Chips（建议芯片）
 * ============================================================ */
.ta-chips {
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
    margin-top: 12px;
    margin-bottom: 16px;
}

.ta-chip {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 7px 12px;
    font-size: 13px;
    color: var(--text-2);
    background: var(--bg);
    border: 1px solid var(--border);
    border-radius: 999px;
    cursor: pointer;
    transition: all 0.15s ease;
    font-family: var(--font-sans);
}

.ta-chip:hover {
    background: var(--primary-50);
    border-color: var(--primary-100);
    color: var(--primary-700);
}

.ta-chip-icon {
    font-size: 12px;
    opacity: 0.7;
}

/* ============================================================
 * Chat Bubble（对话气泡）
 * ============================================================ */
.ta-chat {
    margin-bottom: 14px;
}

.ta-chat-meta {
    display: flex;
    align-items: center;
    gap: 10px;
    font-size: 12px;
    color: var(--text-3);
    margin-bottom: 6px;
}

.ta-chat-avatar {
    width: 24px;
    height: 24px;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 12px;
}

.ta-chat-avatar.user {
    background: var(--bg);
    border: 1px solid var(--border);
}

.ta-chat-avatar.bot {
    background: linear-gradient(135deg, var(--primary-500), var(--primary-700));
    color: white;
}

.ta-chat-name {
    font-weight: 500;
    color: var(--text-2);
}

.ta-chat-time {
    color: var(--text-3);
    font-family: var(--font-mono);
    font-size: 11px;
}

.ta-chat-bubble {
    background: var(--bg);
    border: 1px solid var(--border);
    border-radius: var(--radius-sm);
    padding: 12px 16px;
    font-size: 14px;
    line-height: 1.6;
    color: var(--text-1);
    border-top-left-radius: 2px;
}

.ta-chat-bubble.bot {
    background: var(--primary-50);
    border-color: var(--primary-100);
    color: var(--primary-700);
    border-top-left-radius: 2px;
}

/* ============================================================
 * Pill（小标签）
 * ============================================================ */
.ta-pill {
    display: inline-flex;
    align-items: center;
    gap: 3px;
    padding: 2px 8px;
    background: var(--surface-2);
    border-radius: 999px;
    font-size: 11px;
    font-weight: 500;
    color: var(--text-2);
}

.ta-pill-default {
    background: var(--surface-2);
    color: var(--text-2);
}

.ta-pill-rating {
    background: var(--primary-50);
    color: var(--primary-700);
}

.ta-pill-price {
    background: var(--success-50);
    color: var(--success);
}

.ta-pill-star {
    background: #FEF3C7;
    color: #B45309;
}

/* ============================================================
 * Day Card（每日行程大卡片）
 * ============================================================ */
.ta-day-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    margin-bottom: 16px;
    box-shadow: var(--shadow-sm);
    overflow: hidden;
}

.ta-day-card-header {
    display: flex;
    align-items: center;
    gap: 14px;
    padding: 18px 24px;
    background: var(--surface-2);
    border-bottom: 1px solid var(--border);
}

.ta-day-number {
    width: 44px;
    height: 44px;
    background: linear-gradient(135deg, var(--primary-500), var(--primary-700));
    color: white;
    border-radius: 10px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 14px;
    font-weight: 700;
    box-shadow: 0 2px 4px rgba(99, 102, 241, 0.2);
    flex-shrink: 0;
}

.ta-day-info {
    flex: 1;
    min-width: 0;
}

.ta-day-title {
    font-size: 16px;
    font-weight: 600;
    color: var(--text-1);
    margin-bottom: 2px;
    letter-spacing: -0.01em;
}

.ta-day-date {
    font-size: 13px;
    color: var(--text-3);
    font-feature-settings: 'tnum';
}

.ta-day-cost {
    font-size: 14px;
    font-weight: 500;
    color: var(--text-2);
    font-feature-settings: 'tnum';
}

.ta-day-cost strong {
    color: var(--primary-600);
    font-weight: 700;
}

.ta-day-body {
    display: grid;
    grid-template-columns: 1fr 1.4fr;
    gap: 0;
}

@media (max-width: 768px) {
    .ta-day-body {
        grid-template-columns: 1fr;
    }
}

.ta-day-col {
    padding: 20px 24px;
}

.ta-day-col + .ta-day-col {
    border-left: 1px solid var(--border);
}

@media (max-width: 768px) {
    .ta-day-col + .ta-day-col {
        border-left: none;
        border-top: 1px solid var(--border);
    }
}

.ta-day-section {
    padding: 10px 0;
    border-bottom: 1px dashed var(--border);
}

.ta-day-section:first-child { padding-top: 0; }
.ta-day-section:last-child {
    border-bottom: none;
    padding-bottom: 0;
}

.ta-section-label {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 11px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--text-3);
    margin-bottom: 8px;
}

.ta-section-icon {
    width: 22px;
    height: 22px;
    background: var(--surface-2);
    border-radius: 6px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-size: 12px;
    flex-shrink: 0;
}

.ta-section-icon.transport { background: var(--primary-50); }
.ta-section-icon.hotel { background: #FEF3C7; }
.ta-section-icon.morning { background: #FEF3C7; }
.ta-section-icon.afternoon { background: #E0E7FF; }
.ta-section-icon.meal { background: var(--success-50); }

.ta-item-name {
    font-size: 14px;
    font-weight: 500;
    color: var(--text-1);
    margin-bottom: 6px;
}

.ta-item-meta {
    font-size: 12px;
    color: var(--text-3);
    display: flex;
    align-items: center;
    gap: 6px;
    flex-wrap: wrap;
}

/* ============================================================
 * Constraint Check
 * ============================================================ */
.ta-constraint-grid {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 12px;
}

@media (max-width: 900px) {
    .ta-constraint-grid {
        grid-template-columns: repeat(2, 1fr);
    }
}

.ta-constraint {
    padding: 14px 16px;
    border-radius: var(--radius-sm);
    border: 1px solid;
    display: flex;
    align-items: center;
    gap: 10px;
}

.ta-constraint.ok {
    background: var(--success-50);
    border-color: #A7F3D0;
}

.ta-constraint.warn {
    background: var(--warning-50);
    border-color: #FDE68A;
}

.ta-constraint-icon {
    width: 24px;
    height: 24px;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 12px;
    font-weight: 700;
    color: white;
    flex-shrink: 0;
}

.ta-constraint.ok .ta-constraint-icon {
    background: var(--success);
}

.ta-constraint.warn .ta-constraint-icon {
    background: var(--warning);
}

.ta-constraint-text {
    font-size: 13px;
    font-weight: 500;
    color: var(--text-1);
}

/* ============================================================
 * Budget Table
 * ============================================================ */
.ta-budget-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 13px;
}

.ta-budget-table th {
    text-align: left;
    padding: 10px 14px;
    background: var(--surface-2);
    color: var(--text-3);
    font-size: 11px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    border-bottom: 1px solid var(--border);
}

.ta-budget-table th:first-child { border-top-left-radius: 8px; }
.ta-budget-table th:last-child { border-top-right-radius: 8px; }

.ta-budget-table td {
    padding: 14px;
    border-bottom: 1px solid var(--border);
    color: var(--text-1);
    font-feature-settings: 'tnum';
    vertical-align: middle;
}

.ta-budget-table tr:last-child td { border-bottom: none; }
.ta-budget-table tr:nth-child(even) td { background: var(--surface-2); }

/* ============================================================
 * Progress Bar
 * ============================================================ */
.ta-progress {
    width: 100%;
    height: 6px;
    background: var(--border);
    border-radius: 999px;
    overflow: hidden;
}

.ta-progress-bar {
    height: 100%;
    background: var(--success);
    border-radius: 999px;
    transition: width 0.3s ease;
}

.ta-progress-bar.warn { background: var(--warning); }
.ta-progress-bar.over { background: var(--error); }
.ta-progress-bar.ok { background: var(--success); }

/* ============================================================
 * Timeline（推理链路）
 * ============================================================ */
.ta-timeline {
    position: relative;
    padding-left: 24px;
}

.ta-timeline::before {
    content: '';
    position: absolute;
    left: 7px;
    top: 8px;
    bottom: 8px;
    width: 2px;
    background: var(--border);
}

.ta-timeline-item {
    position: relative;
    padding-bottom: 20px;
}

.ta-timeline-item:last-child {
    padding-bottom: 0;
}

.ta-timeline-dot {
    position: absolute;
    left: -22px;
    top: 4px;
    width: 12px;
    height: 12px;
    border-radius: 50%;
    background: var(--primary-500);
    border: 3px solid var(--surface);
    box-shadow: 0 0 0 1px var(--primary-100);
}

.ta-timeline-step {
    font-size: 11px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--primary-700);
    margin-bottom: 8px;
}

.ta-tl-block {
    background: var(--surface-2);
    border: 1px solid var(--border);
    border-radius: var(--radius-sm);
    padding: 10px 14px;
    margin-bottom: 8px;
}

.ta-tl-block-label {
    font-size: 11px;
    font-weight: 600;
    color: var(--text-3);
    margin-bottom: 4px;
}

.ta-tl-block-content {
    font-size: 13px;
    line-height: 1.6;
    color: var(--text-2);
    word-break: break-word;
}

.ta-tl-block-content code {
    font-family: var(--font-mono);
    font-size: 12px;
    background: rgba(99, 102, 241, 0.08);
    padding: 1px 6px;
    border-radius: 4px;
    color: var(--primary-700);
}

.ta-tl-block.action { background: var(--primary-50); border-color: var(--primary-100); }
.ta-tl-block.observation { background: var(--success-50); border-color: #A7F3D0; }

/* ============================================================
 * Hero 标题（居中单列）
 * ============================================================ */
.ta-hero-text {
    padding: 8px 0;
}

/* ============================================================
 * Budget Dashboard（预算仪表盘）
 * ============================================================ */
.ta-bd-metric {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 18px 20px;
    transition: all 0.2s ease;
    box-shadow: var(--shadow-sm);
}

.ta-bd-metric:hover {
    box-shadow: var(--shadow-md);
    transform: translateY(-1px);
}

.ta-bd-metric-label {
    font-size: 12px;
    color: var(--text-3);
    font-weight: 500;
    margin-bottom: 6px;
    letter-spacing: 0.02em;
}

.ta-bd-metric-value {
    font-size: 28px;
    font-weight: 700;
    color: var(--text-1);
    line-height: 1.1;
    font-family: var(--font-sans);
}

.ta-bd-metric-hint {
    font-size: 12px;
    color: var(--text-3);
    margin-top: 6px;
}

.ta-bd-metric-primary { border-color: var(--primary-200); }
.ta-bd-metric-primary .ta-bd-metric-value { color: var(--primary-600); }
.ta-bd-metric-primary .ta-bd-metric-hint { color: var(--primary-600); }

.ta-bd-metric-success { border-color: #A7F3D0; background: linear-gradient(180deg, #ECFDF5 0%, var(--surface) 60%); }
.ta-bd-metric-success .ta-bd-metric-value { color: var(--success); }

.ta-bd-metric-error { border-color: #FCA5A5; background: linear-gradient(180deg, #FEF2F2 0%, var(--surface) 60%); }
.ta-bd-metric-error .ta-bd-metric-value { color: #B91C1C; }
.ta-bd-metric-error .ta-bd-metric-hint { color: #B91C1C; font-weight: 500; }

/* ── 单行分类明细 ──────────────────────────────────── */
.ta-bd-row {
    display: grid;
    grid-template-columns: 130px 130px 1fr 50px;
    align-items: center;
    gap: 12px;
    padding: 10px 12px;
    border-bottom: 1px solid var(--border);
    transition: background 0.15s ease;
}
.ta-bd-row:last-child { border-bottom: none; }
.ta-bd-row:hover { background: var(--surface-2); }
.ta-bd-row[data-variant="over"] { background: linear-gradient(90deg, #FEF2F2 0%, transparent 30%); }
.ta-bd-row[data-variant="warn"] { background: linear-gradient(90deg, #FFFBEB 0%, transparent 30%); }

.ta-bd-label {
    font-size: 13px;
    font-weight: 500;
    color: var(--text-2);
    display: flex;
    align-items: center;
}

.ta-bd-numbers {
    font-size: 13px;
    font-family: var(--font-mono);
}
.ta-bd-spent { color: var(--text-1); font-weight: 600; }
.ta-bd-divider { color: var(--text-4); margin: 0 4px; }
.ta-bd-allocated { color: var(--text-3); }

.ta-bd-bar-wrap {
    height: 8px;
    background: var(--surface-2);
    border-radius: 999px;
    overflow: hidden;
    position: relative;
}
.ta-bd-bar {
    height: 100%;
    border-radius: 999px;
    transition: width 0.6s cubic-bezier(0.4, 0, 0.2, 1);
    min-width: 2px;
}

.ta-bd-pct {
    font-size: 13px;
    font-weight: 600;
    text-align: right;
    font-family: var(--font-mono);
}

@media (max-width: 768px) {
    .ta-bd-row {
        grid-template-columns: 1fr 1fr;
        gap: 8px;
    }
    .ta-bd-bar-wrap { grid-column: 1 / -1; }
}

/* ============================================================
 * Score Card（约束评分卡）
 * ============================================================ */
.ta-score-card {
    display: grid;
    grid-template-columns: 180px 1fr;
    gap: 24px;
    padding: 20px 24px;
    border-radius: var(--radius);
    border: 1px solid var(--border);
    box-shadow: var(--shadow-sm);
}

.ta-score-left {
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: center;
    border-right: 1px solid rgba(0, 0, 0, 0.06);
    padding-right: 20px;
}

.ta-score-grade {
    font-size: 56px;
    font-weight: 800;
    line-height: 1;
    letter-spacing: -0.02em;
    font-family: var(--font-sans);
}

.ta-score-meta {
    margin-top: 8px;
    text-align: center;
}

.ta-score-score {
    font-size: 22px;
    font-weight: 700;
    line-height: 1.2;
    font-family: var(--font-mono);
}

.ta-score-hint {
    font-size: 11px;
    color: var(--text-3);
    margin-top: 4px;
}

.ta-score-right {
    display: flex;
    flex-direction: column;
    gap: 4px;
    justify-content: center;
}

.ta-score-item {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 4px 0;
}

@media (max-width: 768px) {
    .ta-score-card {
        grid-template-columns: 1fr;
        gap: 12px;
    }
    .ta-score-left {
        border-right: none;
        border-bottom: 1px solid rgba(0, 0, 0, 0.06);
        padding-right: 0;
        padding-bottom: 12px;
    }
}

/* ============================================================
 * Trace Stream（推理回放流）
 * ============================================================ */
.ta-trace-stream {
    border: 1px solid var(--border);
    border-radius: var(--radius);
    background: var(--surface);
    padding: 8px;
    max-height: 600px;
    overflow-y: auto;
    box-shadow: var(--shadow-sm);
}

.ta-trace-stream .ta-timeline {
    margin: 0;
}

/* 让新出现的 step 有淡入动画 */
.ta-trace-stream .ta-tl-block:last-child {
    animation: taTraceFadeIn 0.3s ease-out;
}

@keyframes taTraceFadeIn {
    from { opacity: 0; transform: translateY(-4px); }
    to { opacity: 1; transform: translateY(0); }
}

/* ============================================================
 * Preference Profile（偏好画像）
 * ============================================================ */
.ta-pref-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 4px 0;
    font-size: 12px;
    border-bottom: 1px dashed rgba(0, 0, 0, 0.04);
}
.ta-pref-row:last-child { border-bottom: none; }
.ta-pref-label { color: var(--text-3); }
.ta-pref-value {
    color: var(--text-1);
    font-weight: 500;
    font-family: var(--font-mono);
    font-size: 11px;
}

/* ============================================================
 * Weather Bar（天气条 · v4）
 * ============================================================ */
.ta-wx-wrap {
    background: linear-gradient(135deg, #EFF6FF 0%, var(--surface) 50%);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 16px 18px;
    margin-bottom: 8px;
}

.ta-wx-header {
    display: flex;
    align-items: baseline;
    gap: 12px;
    margin-bottom: 12px;
}

.ta-wx-title {
    font-size: 14px;
    font-weight: 600;
    color: var(--text-1);
}

.ta-wx-tempavg {
    margin-left: auto;
    font-size: 12px;
    color: var(--text-3);
    font-family: var(--font-mono);
}

.ta-wx-strip {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(70px, 1fr));
    gap: 6px;
}

.ta-wx-day {
    background: rgba(255, 255, 255, 0.6);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 8px 4px;
    text-align: center;
    transition: all 0.2s ease;
}

.ta-wx-day:hover {
    background: rgba(255, 255, 255, 0.95);
    transform: translateY(-1px);
    box-shadow: var(--shadow-sm);
}

.ta-wx-date {
    font-size: 10px;
    color: var(--text-3);
    margin-bottom: 4px;
}

.ta-wx-icon {
    font-size: 24px;
    line-height: 1.2;
    margin: 2px 0;
}

.ta-wx-text {
    font-size: 11px;
    color: var(--text-2);
    margin-bottom: 2px;
}

.ta-wx-temp {
    font-size: 12px;
    color: var(--text-1);
    font-family: var(--font-mono);
    font-weight: 500;
}

.ta-wx-rain {
    font-size: 10px;
    margin-top: 2px;
    font-family: var(--font-mono);
}

.ta-wx-warn {
    margin-top: 12px;
    padding: 8px 12px;
    background: linear-gradient(90deg, #FEF3C7 0%, transparent 100%);
    border-left: 3px solid #F59E0B;
    border-radius: 4px;
    font-size: 12px;
    color: #92400E;
}

/* ============================================================
 * Currency Toggle（币种切换 · v4）
 * ============================================================ */
.ta-cur-banner {
    background: linear-gradient(90deg, #EEF2FF 0%, transparent 100%);
    border: 1px solid var(--primary-200);
    border-radius: 6px;
    padding: 8px 14px;
    font-size: 13px;
    color: var(--text-2);
    margin-bottom: 12px;
}

/* ============================================================
 * Plan Variants A/B/C（多方案对比 · v4）
 * ============================================================ */
.ta-var-row {
    display: grid;
    grid-template-columns: 56px 1fr 140px;
    align-items: center;
    gap: 16px;
    padding: 14px 18px;
    border: 1px solid var(--border);
    border-radius: var(--radius);
    margin-bottom: 8px;
    cursor: pointer;
    transition: all 0.2s ease;
    box-shadow: var(--shadow-sm);
}

.ta-var-row:hover {
    transform: translateY(-1px);
    box-shadow: var(--shadow-md);
}

.ta-var-row[data-tier="A"] { border-left: 4px solid #6366F1; }
.ta-var-row[data-tier="B"] { border-left: 4px solid #10B981; }
.ta-var-row[data-tier="C"] { border-left: 4px solid #F59E0B; }

.ta-var-badge {
    width: 40px;
    height: 40px;
    border-radius: 10px;
    color: white;
    font-size: 18px;
    font-weight: 800;
    display: flex;
    align-items: center;
    justify-content: center;
    box-shadow: 0 2px 6px rgba(0, 0, 0, 0.15);
}

.ta-var-info {
    display: flex;
    flex-direction: column;
    gap: 2px;
}

.ta-var-name {
    font-size: 14px;
    font-weight: 600;
    color: var(--text-1);
}

.ta-var-desc {
    font-size: 12px;
    color: var(--text-3);
}

.ta-var-cost {
    text-align: right;
}

.ta-var-cost-val {
    font-size: 18px;
    font-weight: 700;
    color: var(--text-1);
    font-family: var(--font-mono);
}

.ta-var-cost-hint {
    font-size: 11px;
    color: var(--text-3);
    margin-top: 2px;
}

/* ============================================================
 * Inspiration Cards（灵感卡片 · v4）
 * ============================================================ */
.ta-insp-card {
    position: relative;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    overflow: hidden;
    height: 200px;
    display: flex;
    flex-direction: column;
    transition: all 0.25s ease;
    box-shadow: var(--shadow-sm);
    margin-bottom: 8px;
    cursor: pointer;
}

.ta-insp-card:hover {
    transform: translateY(-3px);
    box-shadow: var(--shadow-md);
    border-color: var(--primary-300);
}

.ta-insp-img {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    object-fit: cover;
    z-index: 0;
}

.ta-insp-fallback {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    display: flex;
    align-items: center;
    justify-content: center;
    z-index: 0;
}
.ta-insp-fallback-icon {
    font-size: 64px;
    filter: drop-shadow(0 2px 4px rgba(0,0,0,0.15));
}

.ta-insp-overlay {
    position: absolute;
    inset: 0;
    background: linear-gradient(180deg,
        rgba(0, 0, 0, 0.05) 0%,
        rgba(0, 0, 0, 0.4) 60%,
        rgba(0, 0, 0, 0.85) 100%);
    z-index: 1;
}

.ta-insp-tag {
    position: absolute;
    top: 10px;
    left: 10px;
    z-index: 2;
    background: rgba(255, 255, 255, 0.9);
    color: var(--text-1);
    font-size: 10px;
    font-weight: 600;
    padding: 3px 8px;
    border-radius: 999px;
    backdrop-filter: blur(4px);
}

.ta-insp-body {
    position: relative;
    z-index: 2;
    margin-top: auto;
    padding: 12px;
    color: white;
}

.ta-insp-title {
    font-size: 14px;
    font-weight: 700;
    line-height: 1.3;
    margin-bottom: 4px;
    text-shadow: 0 1px 4px rgba(0, 0, 0, 0.6);
}

.ta-insp-icon {
    margin-right: 4px;
    font-size: 16px;
}

.ta-insp-meta {
    font-size: 10px;
    color: rgba(255, 255, 255, 0.85);
    margin-bottom: 4px;
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
}

.ta-insp-highlights {
    font-size: 10px;
    color: rgba(255, 255, 255, 0.7);
    line-height: 1.4;
}
</style>
"""
