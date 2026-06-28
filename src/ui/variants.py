"""多方案变体生成器（v4 新增）。

策略：
- 不动 EnhancedTravelAgent.plan() 接口
- 给定一个 base plan，派生『舒适 / 平衡 / 经济』3 个变体
- 变体逻辑：调整酒店星级 + 餐厅档次 + 景点门票 + 交通方式

返回：dict[str, dict]，key='A' | 'B' | 'C'
"""

from __future__ import annotations

import copy
import random
from typing import Any


_VARIANT_NAMES = {"A": "💎 舒适派", "B": "⚖️ 平衡派", "C": "💰 经济派"}
_VARIANT_DESC = {
    "A": "高档酒店 + 米其林餐厅 + VIP 体验",
    "B": "原版 · 兼顾舒适与价格",
    "C": "青旅/民宿 + 免费景点 + 平价美食",
}


def _adjust_hotel(hotel: dict, tier: str) -> dict:
    """按档次调整酒店价格 / 星级。"""
    if not hotel:
        return hotel
    h = copy.deepcopy(hotel)
    base_price = float(h.get("price", 0) or 0)
    if tier == "A":  # +50% 价格, 升 1 星
        h["price"] = round(base_price * 1.6, 0)
        h["star"] = min(5, int(h.get("star", 4)) + 1)
        h["variant"] = "luxury"
    elif tier == "C":  # -40% 价格, 降 1 星
        h["price"] = round(base_price * 0.6, 0)
        h["star"] = max(2, int(h.get("star", 3)) - 1)
        h["variant"] = "budget"
    else:
        h["variant"] = "normal"
    return h


def _adjust_meal(meal: dict, tier: str) -> dict:
    """按档次调整餐食价格。"""
    if not meal or not isinstance(meal, dict):
        return meal
    m = copy.deepcopy(meal)
    base_price = float(m.get("price_per_person", 0) or 0)
    if tier == "A":
        m["price_per_person"] = round(base_price * 1.8, 0)
        m["variant"] = "fine-dining"
    elif tier == "C":
        m["price_per_person"] = round(base_price * 0.5, 0)
        m["variant"] = "budget"
    else:
        m["variant"] = "normal"
    return m


def _adjust_attraction(attr: dict, tier: str) -> dict:
    """按档次调整景点门票。"""
    if not attr:
        return attr
    a = copy.deepcopy(attr)
    if tier == "A":
        a["variant"] = "premium"
    elif tier == "C":
        a["variant"] = "free-or-budget"
    else:
        a["variant"] = "standard"
    return a


def _rescale_budget(plan: dict, scale: float) -> dict:
    """整体预算和花费按 scale 缩放。"""
    p = copy.deepcopy(plan)
    p["total_cost"] = round(p.get("total_cost", 0) * scale, 0)
    bs = p.get("budget_summary", {})
    if bs:
        for cat, val in (bs.get("category_details") or {}).items():
            val["spent"] = round(float(val.get("spent", 0)) * scale, 0)
            val["allocated"] = round(float(val.get("allocated", 0)) * scale, 0)
            val["remaining"] = round(val["allocated"] - val["spent"], 0)
            val["utilization_pct"] = round(
                val["spent"] / val["allocated"] * 100
                if val["allocated"] > 0 else 0, 1
            )
        bs["total_spent"] = round(float(bs.get("total_spent", 0)) * scale, 0)
        bs["remaining"] = round(
            float(bs.get("total_budget", 0)) - bs["total_spent"], 0
        )
        bs["utilization_pct"] = round(
            bs["total_spent"] / float(bs.get("total_budget", 1)) * 100, 1
        )
        bs["by_category"] = {
            cat: round(float(v) * scale, 0)
            for cat, v in (bs.get("by_category") or {}).items()
        }
    return p


def derive_variant(base_plan: dict, tier: str) -> dict:
    """从一个 base plan 派生指定档次的变体。

    Args:
        base_plan: agent.plan() 返回的 plan
        tier: 'A' | 'B' | 'C'

    Returns:
        派生后的 plan
    """
    if tier == "B":
        # 平衡派 = 原版 + 元数据
        p = copy.deepcopy(base_plan)
        p["variant_meta"] = {"tier": "B", "name": _VARIANT_NAMES["B"],
                              "desc": _VARIANT_DESC["B"], "scale": 1.0}
        return p

    p = copy.deepcopy(base_plan)
    scale_map = {"A": 1.5, "C": 0.65}
    p = _rescale_budget(p, scale_map[tier])

    for day in p.get("itinerary", []):
        day["hotel"] = _adjust_hotel(day.get("hotel", {}), tier)
        for meal_name, meal in (day.get("meals") or {}).items():
            if meal:
                day["meals"][meal_name] = _adjust_meal(meal, tier)
        for slot in ("morning", "afternoon"):
            if day.get(slot) and day[slot].get("attraction"):
                day[slot]["attraction"] = _adjust_attraction(
                    day[slot]["attraction"], tier
                )

    p["variant_meta"] = {
        "tier": tier,
        "name": _VARIANT_NAMES[tier],
        "desc": _VARIANT_DESC[tier],
        "scale": scale_map[tier],
    }
    return p


def derive_all(base_plan: dict) -> dict[str, dict]:
    """派生全部 3 个变体。"""
    return {
        tier: derive_variant(base_plan, tier)
        for tier in ("A", "B", "C")
    }


def variant_summary(plan: dict) -> dict[str, Any]:
    """把 plan 摘要成对比表的一行。"""
    meta = plan.get("variant_meta", {})
    bs = plan.get("budget_summary", {})
    return {
        "tier": meta.get("tier", "?"),
        "name": meta.get("name", "?"),
        "desc": meta.get("desc", ""),
        "total_cost": plan.get("total_cost", 0),
        "utilization_pct": bs.get("utilization_pct", 0),
        "days": len(plan.get("itinerary", [])),
    }


def compare_table(variants: dict[str, dict]) -> str:
    """生成 A/B/C 对比表 HTML。"""
    rows = ""
    for tier in ("A", "B", "C"):
        p = variants[tier]
        s = variant_summary(p)
        badge_color = {
            "A": "#6366F1", "B": "#10B981", "C": "#F59E0B"
        }.get(tier, "#6B7280")
        bg = {
            "A": "linear-gradient(135deg, #EEF2FF 0%, transparent 100%)",
            "B": "linear-gradient(135deg, #ECFDF5 0%, transparent 100%)",
            "C": "linear-gradient(135deg, #FFFBEB 0%, transparent 100%)",
        }.get(tier, "")
        rows += f"""
<div class="ta-var-row" style="background: {bg};" data-tier="{tier}">
    <div class="ta-var-badge" style="background: {badge_color};">{tier}</div>
    <div class="ta-var-info">
        <div class="ta-var-name">{s['name']}</div>
        <div class="ta-var-desc">{s['desc']}</div>
    </div>
    <div class="ta-var-cost">
        <div class="ta-var-cost-val">¥{s['total_cost']:,.0f}</div>
        <div class="ta-var-cost-hint">使用率 {s['utilization_pct']:.0f}%</div>
    </div>
</div>
"""
    return rows