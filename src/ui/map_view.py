"""地图视图（v3 新增）。

策略：
1. 用 location_tool.location_search() 查每个 POI 坐标
2. 没查到用城市默认坐标 + 随机抖动（避免点重叠）
3. 用 plotly.scatter_mapbox 免费底图（无需 token）
"""

from __future__ import annotations

import random
from typing import Any

import streamlit as st


# 城市默认坐标（避免空 POI 时地图空白）
CITY_DEFAULT = {
    "北京": (39.9042, 116.4074), "上海": (31.2304, 121.4737),
    "广州": (23.1291, 113.2644), "深圳": (22.5431, 114.0579),
    "成都": (30.5728, 104.0668), "杭州": (30.2741, 120.1551),
    "西安": (34.3416, 108.9398), "重庆": (29.5630, 106.5516),
    "南京": (32.0603, 118.7969), "苏州": (31.2989, 120.5853),
    "三亚": (18.2528, 109.5119), "丽江": (26.8721, 100.2330),
    "大理": (25.6065, 100.2679), "昆明": (25.0389, 102.7183),
    "拉萨": (29.6500, 91.1000), "西宁": (36.6171, 101.7782),
    "哈尔滨": (45.8038, 126.5350), "长春": (43.8868, 125.3245),
    "沈阳": (41.8057, 123.4315), "大连": (38.9140, 121.6147),
    "厦门": (24.4798, 118.0894), "青岛": (36.0671, 120.3826),
    "武汉": (30.5928, 114.3055), "长沙": (28.2282, 112.9388),
    "黄山": (29.7148, 118.3376), "张家界": (29.1170, 110.4791),
    "九寨沟": (33.2604, 103.9234), "凤凰": (27.9483, 109.5991),
    "海南": (19.5664, 109.9498), "新疆": (43.8256, 87.6168),
    "西藏": (29.6500, 91.1000), "云南": (25.0389, 102.7183),
    "京都": (35.0116, 135.7681), "东京": (35.6762, 139.6503),
    "大阪": (34.6937, 135.5023), "首尔": (37.5665, 126.9780),
    "曼谷": (13.7563, 100.5018), "新加坡": (1.3521, 103.8198),
}


def _jitter_coord(base: tuple[float, float], seed: str = "") -> tuple[float, float]:
    """在基准坐标 ±0.01° 抖动，避免 POI 完全重叠。"""
    rng = random.Random(seed)
    return (base[0] + rng.uniform(-0.015, 0.015),
            base[1] + rng.uniform(-0.015, 0.015))


def _resolve_coord(
    name: str,
    city: str,
    used: set[tuple[float, float]],
) -> tuple[float, float] | None:
    """解析 POI 坐标：(1) location_search (2) 城市默认 + 抖动去重。"""
    try:
        from src.tools.location_tool import location_search
        info = location_search(name)
        lat = float(info.get("latitude", 0))
        lng = float(info.get("longitude", 0))
        if lat != 0 and lng != 0 and (lat, lng) != (25.0408, 102.7129):
            return (lat, lng)
    except Exception:
        pass

    base = CITY_DEFAULT.get(city) or CITY_DEFAULT.get("北京")
    coord = _jitter_coord(base, seed=name)
    # 去重：最多 20 次尝试
    for _ in range(20):
        if coord not in used:
            return coord
        coord = _jitter_coord(base, seed=name + str(_))
    return coord


def _collect_poi(plan: dict[str, Any]) -> list[dict[str, Any]]:
    """收集行程中所有 POI。"""
    destination = (
        plan.get("destination")
        or plan.get("preferences", {}).get("destination", "")
    )
    pois: list[dict[str, Any]] = []
    used: set[tuple[float, float]] = set()

    for day in plan.get("itinerary", []):
        day_num = day.get("day", 0)

        # 景点
        for slot in ("morning", "afternoon"):
            a = (day.get(slot) or {}).get("attraction")
            if a and a.get("name"):
                coord = _resolve_coord(a["name"], destination, used)
                if coord:
                    used.add(coord)
                    pois.append({
                        "name": a["name"],
                        "lat": coord[0],
                        "lng": coord[1],
                        "day": day_num,
                        "category": "🎫 景点",
                        "rating": a.get("rating", ""),
                        "price": a.get("ticket_price", 0),
                    })

        # 餐厅
        for meal_name, meal in (day.get("meals") or {}).items():
            if meal and isinstance(meal, dict) and meal.get("name"):
                coord = _resolve_coord(meal["name"], destination, used)
                if coord:
                    used.add(coord)
                    pois.append({
                        "name": meal["name"],
                        "lat": coord[0],
                        "lng": coord[1],
                        "day": day_num,
                        "category": "🍽️ 餐厅",
                        "cuisine": meal.get("cuisine", ""),
                        "price": meal.get("price_per_person", 0),
                    })

        # 酒店
        hotel = day.get("hotel") or {}
        if hotel.get("name"):
            coord = _resolve_coord(hotel["name"], destination, used)
            if coord:
                used.add(coord)
                pois.append({
                    "name": hotel["name"],
                    "lat": coord[0],
                    "lng": coord[1],
                    "day": day_num,
                    "category": "🏨 酒店",
                    "star": hotel.get("star", ""),
                })

    return pois


def render_map_view(plan: dict[str, Any]) -> None:
    """渲染行程地图视图（pydeck + Carto 免费底图）。

    优势：相比 Plotly scattermapbox，pydeck 在国内访问稳定性更好，
    且底图（Carto CDN）国际可用，标记层渲染完全可控。
    """
    try:
        import pydeck as pdk
    except ImportError:
        st.warning("请先安装 pydeck：pip install pydeck")
        return

    pois = _collect_poi(plan)
    if not pois:
        st.markdown(
            '<div style="color: var(--text-3); font-size: 13px; '
            'text-align: center; padding: 24px;">'
            '📍 暂无可在地图上展示的地点</div>',
            unsafe_allow_html=True,
        )
        return

    # 颜色按 day 分
    palette = [
        [99, 102, 241],   # Indigo
        [16, 185, 129],   # Emerald
        [245, 158, 11],   # Amber
        [239, 68, 68],    # Red
        [139, 92, 246],   # Violet
        [236, 72, 153],   # Pink
        [20, 184, 166],   # Teal
        [249, 115, 22],   # Orange
    ]
    days = sorted({p["day"] for p in pois})
    color_map = {d: palette[i % len(palette)] for i, d in enumerate(days)}

    # 按 category 分组，每个 category 一层（便于图例）
    layers = []
    cats = {}
    for p in pois:
        cats.setdefault(p["category"], []).append(p)

    # POI 标记层
    for cat, items in cats.items():
        df = [{
            "name": p["name"],
            "lat": p["lat"],
            "lng": p["lng"],
            "day": p["day"],
            "category": cat,
            "color": color_map[p["day"]],
        } for p in items]

        layers.append(pdk.Layer(
            "ScatterplotLayer",
            data=df,
            get_position=["lng", "lat"],
            get_color="color",
            get_radius=180,
            radius_min_pixels=8,
            radius_max_pixels=18,
            pickable=True,
            auto_highlight=True,
        ))

    # 路线层（按 day 连线）
    for day in days:
        day_pois = [p for p in pois if p["day"] == day]
        if len(day_pois) >= 2:
            path = [[p["lng"], p["lat"]] for p in day_pois]
            layers.append(pdk.Layer(
                "PathLayer",
                data=[{"path": path, "color": color_map[day]}],
                get_path="path",
                get_color="color",
                width_scale=4,
                width_min_pixels=2,
            ))

    # 自动取中心
    center_lat = sum(p["lat"] for p in pois) / len(pois)
    center_lng = sum(p["lng"] for p in pois) / len(pois)

    view_state = pdk.ViewState(
        latitude=center_lat,
        longitude=center_lng,
        zoom=11,
        pitch=0,
    )

    # Carto 底图（Carto CDN 全球可访问，免费）
    # positron 浅色白底，dark-matter 深色
    carto_style = (
        "https://basemaps.cartocdn.com/gl/positron-gl-style/style.json"
    )

    deck = pdk.Deck(
        layers=layers,
        initial_view_state=view_state,
        map_style=carto_style,
        tooltip={
            "html": "<b>{name}</b><br/>第 {day} 天 · {category}",
            "style": {"backgroundColor": "#1F2937", "color": "white",
                       "fontSize": "12px", "padding": "6px 10px",
                       "borderRadius": "4px"},
        },
    )

    st.pydeck_chart(deck, use_container_width=True)

    # 地图下方图例说明
    st.markdown(
        '<div style="font-size: 11px; color: var(--text-3); '
        'text-align: center; margin-top: -8px;">'
        f'共 {len(pois)} 个 POI · {len(days)} 天 · '
        '同色为同一天的连线 · 点为景点/餐厅/酒店</div>',
        unsafe_allow_html=True,
    )