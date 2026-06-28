"""景点查询工具封装：直接读取 CSV 数据库。"""

from __future__ import annotations

import csv
import logging
import random
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)


def _find_db_path() -> Path | None:
    project = Path(__file__).parent.parent.parent
    for p in [
        project / "benchmark" / "deepplanning" / "travelplanning" / "database" / "attractions.csv",
        project / "Qwen-Agent" / "benchmark" / "deepplanning" / "travelplanning" / "database" / "attractions.csv",
    ]:
        if p.exists():
            return p
    return None


def _load_attractions(city: str) -> list[dict[str, Any]]:
    db_path = _find_db_path()
    if db_path is None:
        return []

    try:
        attractions = []
        with open(db_path, encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                row_city = row.get("city", "")
                if city not in row_city:
                    continue
                try:
                    rating = float(row.get("rating", 4.0))
                except (ValueError, TypeError):
                    rating = 4.0
                try:
                    ticket = float(row.get("ticket_price", 0))
                except (ValueError, TypeError):
                    ticket = 0

                attractions.append({
                    "attraction_id": row.get("attraction_id", ""),
                    "name": row.get("attraction_name", row.get("name", "")),
                    "city": row_city,
                    "rating": rating,
                    "ticket_price": ticket,
                    "opening_hours": f"{row.get('opening_time', '08:00')}-{row.get('closing_time', '18:00')}",
                    "description": row.get("description", ""),
                    "popularity": int(float(row.get("popularity", 5000))),
                    "type": row.get("attraction_type", ""),
                })
        return attractions
    except Exception as e:
        logger.warning(f"读取景点数据库失败: {e}")
        return []


def recommend_attractions(city: str, sort_by: str = "rating", preference: Optional[dict] = None) -> list[dict[str, Any]]:
    attractions = _load_attractions(city)

    if not attractions:
        attractions = _mock(city)
    else:
        if sort_by == "rating":
            attractions.sort(key=lambda x: x["rating"], reverse=True)
        elif sort_by == "popularity":
            attractions.sort(key=lambda x: x.get("popularity", 0), reverse=True)
        elif sort_by == "price":
            attractions.sort(key=lambda x: x.get("ticket_price", 0))

    logger.info(f"[AttractionTool] 推荐 {city} 景点，返回 {len(attractions)} 个")
    return attractions


def query_attraction_details(attraction_id: str) -> dict[str, Any]:
    return _mock_detail(attraction_id)


def get_attraction_details(attraction_id: str) -> dict[str, Any]:
    return _mock_detail(attraction_id)


def _mock_detail(attraction_id: str) -> dict[str, Any]:
    return {
        "attraction_id": attraction_id,
        "name": "景点详情",
        "description": "景点详细介绍内容",
        "ticket_price": 80.0,
        "opening_hours": "08:00-18:00",
        "transport_guide": "乘坐地铁X号线，在Y站下车，步行500米即到",
        "suggested_duration": "建议游玩3-4小时",
        "tips": "建议上午前往，避开人流高峰",
    }


def _mock(city: str) -> list[dict[str, Any]]:
    """15 城市真实景点兜底数据（每个城市 8-10 个）"""
    data = {
        # ── 中国大陆 ────────────────────────────────────────
        "昆明": [
            ("石林风景名胜区", 4.7, 130), ("滇池", 4.5, 0),
            ("云南民族村", 4.4, 90), ("翠湖公园", 4.5, 0),
            ("西山龙门", 4.4, 30), ("官渡古镇", 4.3, 0),
            ("金马碧鸡坊", 4.3, 0), ("大观公园", 4.2, 0),
        ],
        "大理": [
            ("洱海", 4.6, 0), ("大理古城", 4.5, 0),
            ("苍山", 4.4, 40), ("崇圣寺三塔", 4.5, 75),
            ("蝴蝶泉", 4.2, 35), ("喜洲古镇", 4.4, 0),
            ("双廊古镇", 4.5, 0), ("南诏风情岛", 4.3, 50),
        ],
        "丽江": [
            ("丽江古城", 4.7, 0), ("玉龙雪山", 4.6, 130),
            ("泸沽湖", 4.5, 0), ("束河古镇", 4.5, 0),
            ("拉市海", 4.3, 30), ("玉水寨", 4.3, 0),
            ("黑龙潭公园", 4.4, 0), ("虎跳峡", 4.5, 45),
        ],
        "北京": [
            ("故宫博物院", 4.8, 60), ("八达岭长城", 4.7, 45),
            ("颐和园", 4.6, 30), ("天坛公园", 4.6, 28),
            ("圆明园", 4.5, 25), ("北海公园", 4.5, 10),
            ("鸟巢", 4.5, 50), ("南锣鼓巷", 4.4, 0),
            ("雍和宫", 4.5, 25), ("798艺术区", 4.5, 0),
            ("慕田峪长城", 4.7, 45), ("恭王府", 4.5, 40),
            ("什刹海", 4.5, 0), ("国家博物馆", 4.7, 0),
            ("香山公园", 4.4, 10), ("北京动物园", 4.4, 19),
            ("水立方", 4.5, 30), ("王府井", 4.4, 0),
            ("国子监雍和宫", 4.5, 25), ("地坛公园", 4.4, 2),
            ("中华世纪坛", 4.4, 30), ("世界公园", 4.3, 100),
        ],
        "上海": [
            ("外滩", 4.6, 0), ("东方明珠", 4.4, 180),
            ("豫园", 4.3, 40), ("上海迪士尼乐园", 4.7, 475),
            ("田子坊", 4.4, 0), ("南京路步行街", 4.4, 0),
            ("上海博物馆", 4.7, 0), ("城隍庙", 4.4, 10),
            ("朱家角古镇", 4.4, 60), ("陆家嘴", 4.6, 0),
            ("上海科技馆", 4.6, 60), ("上海野生动物园", 4.4, 130),
            ("上海自然博物馆", 4.6, 30), ("武康路", 4.4, 0),
            ("上海中心大厦", 4.5, 180), ("新天地", 4.4, 0),
            ("思南公馆", 4.4, 0), ("M50创意园", 4.3, 0),
            ("七宝古镇", 4.3, 0), ("上海大剧院", 4.6, 0),
            ("世纪公园", 4.4, 10),
        ],
        "成都": [
            ("大熊猫繁育研究基地", 4.7, 55), ("宽窄巷子", 4.5, 0),
            ("武侯祠", 4.4, 50), ("锦里古街", 4.5, 0),
            ("都江堰", 4.6, 80), ("青城山", 4.5, 80),
            ("杜甫草堂", 4.5, 50), ("春熙路", 4.4, 0),
            ("人民公园", 4.3, 0), ("金沙遗址博物馆", 4.5, 70),
            ("青羊宫", 4.3, 10), ("望江楼公园", 4.2, 0),
            ("文殊院", 4.4, 0), ("成都博物馆", 4.6, 0),
            ("成都海昌极地海洋公园", 4.4, 180), ("国色天乡", 4.3, 100),
            ("黄龙溪古镇", 4.4, 0), ("洛带古镇", 4.3, 0),
            ("安仁古镇", 4.4, 60), ("成都动物园", 4.3, 20),
            ("四川博物院", 4.6, 0), ("九眼桥酒吧街", 4.4, 0),
            ("太古里", 4.5, 0), ("琴台路", 4.3, 0),
            ("成都植物园", 4.3, 10),
        ],
        "杭州": [
            ("西湖", 4.8, 0), ("灵隐寺", 4.6, 75),
            ("千岛湖", 4.5, 130), ("雷峰塔", 4.4, 40),
            ("宋城", 4.4, 90), ("西溪湿地", 4.5, 60),
            ("断桥残雪", 4.5, 0), ("清河坊街", 4.4, 0),
            ("九溪烟树", 4.5, 0), ("六和塔", 4.4, 30),
            ("京杭大运河", 4.4, 0), ("中国美术学院", 4.5, 0),
            ("钱塘江观潮", 4.5, 0), ("飞来峰", 4.4, 0),
            ("西湖游船", 4.5, 70), ("西泠印社", 4.5, 0),
            ("太子湾公园", 4.4, 0), ("南宋御街", 4.3, 0),
        ],
        "西安": [
            ("秦始皇兵马俑", 4.8, 120), ("大雁塔", 4.5, 50),
            ("西安城墙", 4.4, 54), ("华清宫", 4.5, 110),
            ("回民街", 4.4, 0), ("大唐芙蓉园", 4.5, 90),
            ("陕西历史博物馆", 4.7, 0), ("钟鼓楼", 4.4, 40),
            ("小雁塔", 4.4, 0), ("碑林博物馆", 4.5, 50),
            ("大皮院清真寺", 4.3, 0), ("永兴坊", 4.4, 0),
            ("秦始皇陵", 4.5, 100), ("半坡博物馆", 4.3, 65),
            ("汉阳陵博物馆", 4.4, 90), ("西安博物院", 4.5, 0),
        ],
        "重庆": [
            ("洪崖洞", 4.6, 0), ("解放碑", 4.4, 0),
            ("武隆天生三桥", 4.5, 125), ("磁器口古镇", 4.4, 0),
            ("大足石刻", 4.6, 95), ("长江三峡", 4.6, 0),
            ("南山一棵树观景台", 4.4, 30), ("鹅岭二厂", 4.4, 0),
            ("朝天门", 4.3, 0), ("解放碑步行街", 4.4, 0),
            ("十八梯", 4.4, 0), ("重庆动物园", 4.3, 25),
            ("歌乐山烈士陵园", 4.4, 0), ("四川美术学院", 4.4, 0),
            ("重庆中国三峡博物馆", 4.5, 0), ("南滨路", 4.5, 0),
            ("南山植物园", 4.3, 30), ("重庆欢乐谷", 4.4, 150),
        ],
        "广州": [
            ("广州塔", 4.6, 150), ("陈家祠", 4.5, 10),
            ("沙面岛", 4.5, 0), ("白云山", 4.5, 5),
            ("越秀公园", 4.4, 0), ("上下九步行街", 4.3, 0),
            ("长隆旅游度假区", 4.7, 300), ("岭南印象园", 4.3, 60),
        ],
        # ── 海外/扩展城市 ────────────────────────────────────────
        "京都": [
            ("清水寺", 4.8, 0), ("伏见稻荷大社", 4.7, 0),
            ("岚山", 4.7, 0), ("金阁寺", 4.6, 0),
            ("祇园", 4.5, 0), ("二条城", 4.5, 0),
            ("银阁寺", 4.5, 0), ("平安神宫", 4.6, 0),
            ("天龙寺", 4.5, 0), ("东福寺", 4.6, 0),
        ],
        "大阪": [
            ("大阪城天守阁", 4.6, 0), ("道顿堀", 4.6, 0),
            ("日本环球影城", 4.7, 480), ("心斋桥", 4.5, 0),
            ("通天阁", 4.4, 0), ("大阪海游馆", 4.6, 100),
            ("四天王寺", 4.4, 0), ("天保山摩天轮", 4.5, 60),
        ],
        "东京": [
            ("浅草寺", 4.7, 0), ("东京塔", 4.6, 120),
            ("上野公园", 4.6, 0), ("新宿御苑", 4.6, 0),
            ("皇居外苑", 4.5, 0), ("涩谷十字路口", 4.5, 0),
            ("筑地市场", 4.6, 0), ("明治神宫", 4.7, 0),
            ("银座", 4.5, 0), ("台场", 4.5, 0),
        ],
        "奈良": [
            ("奈良公园", 4.7, 0), ("东大寺", 4.7, 0),
            ("春日大社", 4.7, 0), ("兴福寺", 4.5, 0),
            ("法隆寺", 4.6, 0), ("唐招提寺", 4.5, 0),
            ("若草山", 4.6, 0), ("奈良国立博物馆", 4.5, 0),
        ],
        "首尔": [
            ("景福宫", 4.7, 0), ("南山塔", 4.5, 0),
            ("明洞", 4.5, 0), ("北村韩屋村", 4.6, 0),
            ("东大门设计广场", 4.5, 0), ("昌德宫", 4.6, 0),
            ("弘大商圈", 4.5, 0), ("仁寺洞", 4.4, 0),
        ],
        "曼谷": [
            ("大皇宫", 4.7, 100), ("玉佛寺", 4.7, 0),
            ("卧佛寺", 4.6, 50), ("郑王庙", 4.7, 50),
            ("暹罗商圈", 4.5, 0), ("考山路", 4.4, 0),
            ("湄南河", 4.5, 0), ("四面佛", 4.4, 0),
        ],
    }
    # 兜底：用城市名拼接，不再显示字面量"著名景点"
    attrs = data.get(city, [(f"{city}著名景点", 4.4, 80)])
    results = []
    for name, rating, price in attrs:
        results.append({
            "attraction_id": f"ATTR_{city}_{name[:4]}",
            "name": name,
            "city": city,
            "rating": round(rating + random.uniform(-0.1, 0.1), 1),
            "ticket_price": price,
            "opening_hours": "08:00-18:00",
            "description": "",
            "popularity": random.randint(3000, 10000),
            "type": "景点",
        })
    return results
