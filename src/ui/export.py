"""行程单导出器（v3 新增）。

不依赖 fpdf2/weasyprint 等外部库，直接生成单文件 HTML，
浏览器打开后 Ctrl+P → 保存为 PDF。
"""

from __future__ import annotations

from datetime import datetime
from html import escape
from typing import Any


def _fmt_money(v: float | int | None) -> str:
    if v is None or v == 0:
        return "—"
    return f"¥{float(v):,.0f}"


def _cn_category(cat: str) -> str:
    mapping = {
        "transport": "交通", "flight": "交通", "train": "交通",
        "hotel": "住宿", "accommodation": "住宿",
        "meal": "餐饮", "food": "餐饮", "restaurant": "餐饮",
        "attraction": "门票", "ticket": "门票",
        "shopping": "购物", "misc": "其他",
    }
    return mapping.get(cat, cat)


def _daily_section(day_plan: dict[str, Any]) -> str:
    """渲染单日 HTML 段落。"""
    day_num = day_plan.get("day", 0)
    date = day_plan.get("date", "")
    title = (
        day_plan.get("title")
        or day_plan.get("theme")
        or f"第 {day_num} 天"
    )

    parts = [f'<section class="day">']
    parts.append(
        f'<h2><span class="day-badge">D{day_num}</span> '
        f'{escape(title)} <span class="day-date">{escape(date)}</span></h2>'
    )

    # 交通
    transport = day_plan.get("transport", {}).get("outbound", {})
    if transport:
        if transport.get("train_no"):
            t_text = (
                f"<strong>🚄 {escape(transport.get('train_no', ''))}</strong> "
                f"{escape(transport.get('train_type', ''))} · "
                f"{escape(transport.get('route', ''))} · "
                f"{_fmt_money(transport.get('price'))}"
            )
        else:
            t_text = (
                f"<strong>✈️ {escape(transport.get('flight_no', ''))}</strong> "
                f"{escape(transport.get('airline', ''))} · "
                f"{escape(transport.get('route', ''))} · "
                f"{_fmt_money(transport.get('price'))}"
            )
        parts.append(f'<div class="row"><div class="row-icon">🚄</div><div class="row-body">{t_text}</div></div>')

    # 上午
    morning = day_plan.get("morning", {}).get("attraction")
    if morning:
        parts.append(
            f'<div class="row"><div class="row-icon">🌅</div>'
            f'<div class="row-body">'
            f'<strong>{escape(morning.get("name", ""))}</strong> · '
            f'⭐ {morning.get("rating", "")} · '
            f'{_fmt_money(morning.get("ticket_price"))} · '
            f'{escape(morning.get("duration", ""))}'
            f'</div></div>'
        )

    # 下午
    afternoon = day_plan.get("afternoon", {}).get("attraction")
    if afternoon:
        parts.append(
            f'<div class="row"><div class="row-icon">🌇</div>'
            f'<div class="row-body">'
            f'<strong>{escape(afternoon.get("name", ""))}</strong> · '
            f'⭐ {afternoon.get("rating", "")} · '
            f'{_fmt_money(afternoon.get("ticket_price"))} · '
            f'{escape(afternoon.get("duration", ""))}'
            f'</div></div>'
        )

    # 餐食
    meals = day_plan.get("meals", {})
    if meals:
        meal_lines = []
        for meal_name, m in meals.items():
            if m and isinstance(m, dict):
                cn_name = {
                    "breakfast": "早餐", "lunch": "午餐", "dinner": "晚餐"
                }.get(meal_name, meal_name)
                meal_lines.append(
                    f'{cn_name} · {escape(m.get("name", ""))} '
                    f'<span style="color:#9CA3AF;">({escape(m.get("cuisine", ""))})</span> '
                    f'{_fmt_money(m.get("price_per_person"))}'
                )
        if meal_lines:
            parts.append(
                f'<div class="row"><div class="row-icon">🍽️</div>'
                f'<div class="row-body">' + "<br>".join(meal_lines) + '</div></div>'
            )

    # 住宿
    hotel = day_plan.get("hotel", {})
    if hotel:
        parts.append(
            f'<div class="row"><div class="row-icon">🏨</div>'
            f'<div class="row-body">'
            f'<strong>{escape(hotel.get("name", ""))}</strong> · '
            f'{hotel.get("star", "")} 星 · '
            f'{escape(hotel.get("location", ""))} · '
            f'{_fmt_money(hotel.get("price"))}/晚'
            f'</div></div>'
        )

    parts.append("</section>")
    return "".join(parts)


def render_plan_html(plan: dict[str, Any], request_text: str = "") -> str:
    """渲染完整行程单 HTML（自包含 + 可打印）。"""
    itinerary = plan.get("itinerary", [])
    bs = plan.get("budget_summary", {})
    cc = plan.get("constraint_check", {})

    total_budget = bs.get("total_budget", 0)
    total_cost = plan.get("total_cost", 0)
    remaining = total_budget - total_cost
    util_pct = bs.get("utilization_pct", 0)

    # 评分
    checks = [cc.get("budget_ok"), cc.get("dietary_ok"),
              cc.get("hotel_star_ok"), cc.get("transport_ok")]
    passed = sum(1 for x in checks if x)
    total = len(checks)
    score = int(passed / total * 100) if total else 0
    grade = "A+" if passed == total and not cc.get("warnings") else (
        "A" if passed == total else ("B" if passed >= total - 1 else "C")
    )

    # 分类预算
    cat_rows = ""
    for cat, det in (bs.get("category_details") or {}).items():
        spent = det.get("spent", 0)
        alloc = det.get("allocated", 0)
        util = det.get("utilization_pct", 0)
        over = det.get("over_budget", False)
        row_color = "#EF4444" if over else ("#F59E0B" if util > 90 else "#10B981")
        cat_rows += f"""
<tr>
    <td>{_cn_category(cat)}</td>
    <td style="text-align:right;">{_fmt_money(alloc)}</td>
    <td style="text-align:right;">{_fmt_money(spent)}</td>
    <td style="text-align:right;">{_fmt_money(alloc - spent)}</td>
    <td style="text-align:right; color:{row_color}; font-weight:600;">{util:.0f}%</td>
</tr>
"""

    daily_html = "".join(_daily_section(d) for d in itinerary)

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<title>TravelAgent 行程单 · {escape(plan.get("destination", ""))}</title>
<style>
    * {{ box-sizing: border-box; }}
    body {{
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI",
                     "PingFang SC", "Microsoft YaHei", sans-serif;
        max-width: 900px;
        margin: 0 auto;
        padding: 32px 40px;
        color: #111827;
        line-height: 1.6;
        background: #FFFFFF;
    }}
    .header {{
        border-bottom: 3px solid #6366F1;
        padding-bottom: 20px;
        margin-bottom: 28px;
        display: flex;
        justify-content: space-between;
        align-items: flex-end;
    }}
    .header h1 {{
        margin: 0;
        font-size: 28px;
        color: #111827;
    }}
    .header .meta {{
        font-size: 13px;
        color: #6B7280;
        text-align: right;
    }}
    .summary {{
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: 16px;
        margin-bottom: 24px;
    }}
    .metric {{
        border: 1px solid #E5E7EB;
        border-radius: 8px;
        padding: 12px 16px;
        background: #F9FAFB;
    }}
    .metric .label {{ font-size: 12px; color: #6B7280; }}
    .metric .value {{ font-size: 22px; font-weight: 700; color: #111827; margin-top: 4px; }}
    .metric .hint {{ font-size: 11px; color: #6B7280; margin-top: 2px; }}
    .grade-badge {{
        display: inline-block;
        font-size: 32px;
        font-weight: 800;
        padding: 8px 16px;
        border-radius: 8px;
        background: linear-gradient(135deg, #EEF2FF 0%, #E0E7FF 100%);
        color: #6366F1;
    }}
    .request-box {{
        background: #F3F4F6;
        border-left: 4px solid #6366F1;
        padding: 12px 16px;
        margin-bottom: 24px;
        font-size: 13px;
        color: #374151;
        border-radius: 4px;
    }}
    h2 {{
        font-size: 18px;
        margin: 24px 0 12px;
        padding-bottom: 8px;
        border-bottom: 1px solid #E5E7EB;
        color: #111827;
    }}
    .day {{ margin-bottom: 28px; page-break-inside: avoid; }}
    .day h2 {{
        background: linear-gradient(90deg, #EEF2FF 0%, transparent 100%);
        padding: 8px 12px;
        border-radius: 6px;
        border-bottom: none;
        margin-top: 32px;
    }}
    .day-badge {{
        display: inline-block;
        background: #6366F1;
        color: white;
        font-size: 13px;
        padding: 2px 8px;
        border-radius: 4px;
        margin-right: 8px;
        vertical-align: middle;
        font-weight: 600;
    }}
    .day-date {{
        font-size: 13px;
        color: #6B7280;
        font-weight: 400;
        margin-left: 8px;
    }}
    .row {{
        display: flex;
        gap: 12px;
        padding: 8px 0;
        border-bottom: 1px dashed #F3F4F6;
        font-size: 14px;
    }}
    .row:last-child {{ border-bottom: none; }}
    .row-icon {{ flex: 0 0 24px; }}
    .row-body {{ flex: 1; }}
    table {{
        width: 100%;
        border-collapse: collapse;
        font-size: 13px;
        margin-top: 12px;
    }}
    th, td {{
        padding: 8px 12px;
        border-bottom: 1px solid #E5E7EB;
        text-align: left;
    }}
    th {{
        background: #F9FAFB;
        font-weight: 600;
        color: #374151;
    }}
    .footer {{
        margin-top: 40px;
        padding-top: 16px;
        border-top: 1px solid #E5E7EB;
        font-size: 11px;
        color: #9CA3AF;
        text-align: center;
    }}
    @media print {{
        body {{ padding: 12px 20px; }}
        .day {{ page-break-inside: avoid; }}
        .header {{ page-break-after: avoid; }}
    }}
</style>
</head>
<body>

<div class="header">
    <div>
        <h1>✈ TravelAgent 行程单</h1>
        <div style="font-size: 14px; color: #6B7280; margin-top: 4px;">
            {escape(plan.get("destination", ""))} · {len(itinerary)} 天 ·
            {'超支' if remaining < 0 else '节省'} ¥{abs(remaining):,.0f}
        </div>
    </div>
    <div class="meta">
        <div class="grade-badge">{grade}</div>
        <div style="margin-top: 6px;">{score} 分</div>
        <div style="margin-top: 8px;">生成于 {datetime.now().strftime("%Y-%m-%d %H:%M")}</div>
    </div>
</div>

<div class="summary">
    <div class="metric">
        <div class="label">总预算</div>
        <div class="value">{_fmt_money(total_budget)}</div>
    </div>
    <div class="metric">
        <div class="label">总花费</div>
        <div class="value">{_fmt_money(total_cost)}</div>
        <div class="hint">使用率 {util_pct:.0f}%</div>
    </div>
    <div class="metric">
        <div class="label">剩余</div>
        <div class="value" style="color: {'#EF4444' if remaining < 0 else '#10B981'};">
            {_fmt_money(remaining)}
        </div>
    </div>
    <div class="metric">
        <div class="label">约束</div>
        <div class="value" style="font-size: 18px;">{passed}/{total} 通过</div>
        <div class="hint">{len(cc.get('warnings', []))} 条警告</div>
    </div>
</div>

{f'<div class="request-box"><strong>📝 需求：</strong>{escape(request_text)}</div>' if request_text else ''}

<h2>💰 预算明细</h2>
<table>
    <thead>
        <tr>
            <th>类别</th><th>分配</th><th>已花</th><th>剩余</th><th style="text-align:right;">利用率</th>
        </tr>
    </thead>
    <tbody>{cat_rows or '<tr><td colspan="5" style="text-align:center; color:#9CA3AF;">无数据</td></tr>'}</tbody>
</table>

<h2>📅 每日行程</h2>
{daily_html or '<div style="color:#9CA3AF;">无行程数据</div>'}

<div class="footer">
    TravelAgent · 多 Agent 协作 · ReAct 推理 · 智能差旅规划<br>
    本文档由 TravelAgent 自动生成
</div>

</body>
</html>
"""