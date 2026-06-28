"""高德地图视图（v4 新增 · 可选）。

策略：
- 必须有 AMAP_KEY（环境变量或 st.secrets），否则 fallback 到 Plotly
- 用 st.components.v1.html 注入 JS SDK + 自定义地图容器
- 标记景点 / 餐厅 / 酒店（不同图标）
- 自动计算中心 + 缩放
- 点击 marker 弹窗显示信息
"""

from __future__ import annotations

import os
from html import escape
from typing import Any

import streamlit as st


def get_amap_key() -> str | None:
    """获取高德 Key。"""
    try:
        from src.config import settings  # type: ignore
        key = getattr(settings, "amap_key", None) if settings else None
    except Exception:
        key = None
    if not key:
        key = os.environ.get("AMAP_KEY")
    if not key:
        try:
            key = st.secrets.get("AMAP_KEY")  # type: ignore
        except Exception:
            pass
    return key


def _marker_icon(category: str) -> str:
    return {
        "attraction": "https://webapi.amap.com/theme/v1.3/markers/n/mark_b.png",
        "meal": "https://webapi.amap.com/theme/v1.3/markers/n/mark_r.png",
        "hotel": "https://webapi.amap.com/theme/v1.3/markers/n/mark_g.png",
    }.get(category, "https://webapi.amap.com/theme/v1.3/markers/n/mark_bs.png")


def _collect_poi_for_amap(plan: dict[str, Any]) -> list[dict]:
    """收集 POI 用 location_search 查坐标（带 fallback）。"""
    from src.ui.map_view import _resolve_coord
    destination = (
        plan.get("destination")
        or plan.get("preferences", {}).get("destination", "")
    )
    pois = []
    used = set()
    for day in plan.get("itinerary", []):
        day_num = day.get("day", 0)
        for slot in ("morning", "afternoon"):
            a = (day.get(slot) or {}).get("attraction")
            if a and a.get("name"):
                coord = _resolve_coord(a["name"], destination, used)
                if coord:
                    used.add(coord)
                    pois.append({
                        "name": a["name"],
                        "lat": coord[0], "lng": coord[1],
                        "day": day_num, "category": "attraction",
                        "info": f"⭐ {a.get('rating', '')} · "
                                f"¥{a.get('ticket_price', 0):.0f}",
                    })
        for meal_name, meal in (day.get("meals") or {}).items():
            if meal and isinstance(meal, dict) and meal.get("name"):
                coord = _resolve_coord(meal["name"], destination, used)
                if coord:
                    used.add(coord)
                    pois.append({
                        "name": meal["name"],
                        "lat": coord[0], "lng": coord[1],
                        "day": day_num, "category": "meal",
                        "info": f"{meal.get('cuisine', '')} · "
                                f"¥{meal.get('price_per_person', 0):.0f}",
                    })
        hotel = day.get("hotel") or {}
        if hotel.get("name"):
            coord = _resolve_coord(hotel["name"], destination, used)
            if coord:
                used.add(coord)
                pois.append({
                    "name": hotel["name"],
                    "lat": coord[0], "lng": coord[1],
                    "day": day_num, "category": "hotel",
                    "info": f"{hotel.get('star', '')} 星 · "
                            f"¥{hotel.get('price', 0):.0f}/晚",
                })
    return pois


def render_amap_view(plan: dict[str, Any], height: int = 480) -> None:
    """渲染高德地图。"""
    key = get_amap_key()
    if not key:
        st.info(
            "🗺️ **高德地图** 未配置（缺少 `AMAP_KEY`）。\n\n"
            "如需启用更精确的地图与路径规划功能：\n"
            "1. 访问 https://lbs.amap.com/dev/key/app 注册并申请 Web 端 Key\n"
            "2. 在 `.env` 中添加 `AMAP_KEY=your_key`\n"
            "3. 重启服务\n\n"
            "当前使用 Plotly 备用视图。"
        )
        return

    pois = _collect_poi_for_amap(plan)
    if not pois:
        st.caption("暂无可在地图上展示的地点")
        return

    # 计算中心
    center_lat = sum(p["lat"] for p in pois) / len(pois)
    center_lng = sum(p["lng"] for p in pois) / len(pois)

    # 注入 JS
    map_id = f"amap_{id(plan)}"
    poi_json = "[" + ",".join(
        f'{{"name":"{escape(p["name"])}","lat":{p["lat"]},'
        f'"lng":{p["lng"]},"day":{p["day"]},'
        f'"cat":"{p["category"]}",'
        f'"icon":"{_marker_icon(p["category"])}",'
        f'"info":"{escape(p["info"])}"}}'
        for p in pois
    ) + "]"

    html = f"""
<div id="{map_id}" style="width: 100%; height: {height}px; border-radius: 8px; overflow: hidden;"></div>
<script>
(function() {{
    const key = "{key}";
    const pois = {poi_json};
    const center = [{center_lng}, {center_lat}];

    // 动态加载高德 SDK
    if (!window.AMap) {{
        const s = document.createElement('script');
        s.src = 'https://webapi.amap.com/maps?v=2.0&key=' + key;
        s.onload = initMap;
        document.head.appendChild(s);
    }} else {{
        initMap();
    }}

    function initMap() {{
        const map = new AMap.Map('{map_id}', {{
            zoom: 11,
            center: center,
            mapStyle: 'amap://styles/normal',
        }});

        const infoWindow = new AMap.InfoWindow({{offset: new AMap.Pixel(0, -30)}});

        pois.forEach(p => {{
            const marker = new AMap.Marker({{
                position: [p.lng, p.lat],
                icon: new AMap.Icon({{
                    size: new AMap.Size(25, 34),
                    image: p.icon,
                    imageSize: new AMap.Size(25, 34),
                }}),
                title: 'D' + p.day + ' · ' + p.name,
            }});
            marker.on('click', function() {{
                infoWindow.setContent(
                    '<div style="padding: 8px;">' +
                    '<div style="font-weight: 600; margin-bottom: 4px;">' + p.name + '</div>' +
                    '<div style="color: #6B7280; font-size: 12px;">D' + p.day + ' · ' + p.cat + '</div>' +
                    '<div style="color: #374151; font-size: 12px; margin-top: 4px;">' + p.info + '</div>' +
                    '</div>'
                );
                infoWindow.open(map, marker.getPosition());
            }});
            map.add(marker);
        }});

        map.setFitView();
    }};
}})();
</script>
"""

    st.components.v1.html(html, height=height + 20)
    st.caption(
        f"高德地图 · 共 {len(pois)} 个 POI · "
        "点击 marker 查看详情 · 可拖拽缩放"
    )