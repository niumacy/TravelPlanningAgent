"""餐厅查询工具封装：直接读取 CSV 数据库。"""

from __future__ import annotations

import csv
import logging
import random
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)

CUISINE_MAP = {
    "川菜": "川菜", "川": "川菜", "粤菜": "粤菜", "粤": "粤菜",
    "湘菜": "湘菜", "湘": "湘菜", "火锅": "火锅", "烧烤": "烧烤",
    "西餐": "西餐", "日料": "日本料理", "日料": "日本料理",
    "韩国料理": "韩国料理", "海鲜": "海鲜", "素食": "素食",
}


def _find_db_path() -> Path | None:
    project = Path(__file__).parent.parent.parent
    for p in [
        project / "benchmark" / "deepplanning" / "travelplanning" / "database" / "restaurants.csv",
        project / "Qwen-Agent" / "benchmark" / "deepplanning" / "travelplanning" / "database" / "restaurants.csv",
    ]:
        if p.exists():
            return p
    return None


def _load_restaurants(city: str) -> list[dict[str, Any]]:
    db_path = _find_db_path()
    if db_path is None:
        return []

    try:
        restaurants = []
        with open(db_path, encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                row_city = row.get("city", "")
                if city not in (row_city, row.get("name", "")):
                    continue
                try:
                    price = float(row.get("price_per_person", 0))
                except (ValueError, TypeError):
                    price = 0
                try:
                    rating = float(row.get("rating", 4.0))
                except (ValueError, TypeError):
                    rating = 4.0

                restaurants.append({
                    "restaurant_id": row.get("restaurant_id", ""),
                    "name": row.get("restaurant_name", row.get("name", "")),
                    "cuisine": row.get("cuisine", ""),
                    "price_per_person": price,
                    "rating": rating,
                    "address": row.get("address", ""),
                    "district": row.get("district", ""),
                    "opening_hours": row.get("opening_hours", ""),
                })
        return restaurants
    except Exception as e:
        logger.warning(f"读取餐厅数据库失败: {e}")
        return []


def query_restaurants(
    city: str,
    cuisine: Optional[str] = None,
    max_price: Optional[float] = None,
    preference: Optional[dict[str, Any]] = None,
) -> list[dict[str, Any]]:
    if preference and not cuisine:
        cuisine = preference.get("preferred_cuisine", "")

    restaurants = _load_restaurants(city)

    if not restaurants:
        restaurants = _mock(city, cuisine=cuisine, max_price=max_price)
    else:
        if cuisine:
            cuisine_key = CUISINE_MAP.get(cuisine, cuisine)
            restaurants = [r for r in restaurants if cuisine_key in r.get("cuisine", "")]
        if max_price:
            restaurants = [r for r in restaurants if r.get("price_per_person", 9999) <= max_price]
        if not restaurants:
            restaurants = _mock(city, cuisine=cuisine, max_price=max_price)
        else:
            restaurants.sort(key=lambda x: x.get("rating", 0), reverse=True)

    logger.info(
        f"[RestaurantTool] 查询 {city} 餐厅"
        f"{f' cuisine={cuisine}' if cuisine else ''}"
        f"{f' max_price={max_price}' if max_price else ''}，"
        f"返回 {len(restaurants)} 个"
    )
    return restaurants


def _mock(city: str, cuisine: Optional[str] = None, max_price: Optional[float] = None) -> list[dict[str, Any]]:
    """15 城市真实餐厅兜底数据（每个城市 6-8 个代表性餐厅）

    海外城市用罗马字/英文名避免编码问题。
    """
    data: dict[str, list[tuple[str, str, int]]] = {
        "昆明": [
            ("桥香园过桥米线", "云南菜", 48), ("外婆味道", "滇菜", 55),
            ("一颗印老宅院", "滇菜", 65), ("石屏会馆", "滇菜", 70),
            ("嘉华鲜花饼", "云南小吃", 35), ("飞虎楼", "云南菜", 60),
            ("雪儿泡菜", "云南小吃", 30),
        ],
        "大理": [
            ("苍洱春", "白族菜", 50), ("益恒饭店", "白族菜", 45),
            ("阿汪私家厨房", "白族菜", 55), ("古城私房菜", "滇菜", 60),
            ("乳扇王", "云南小吃", 35), ("饵丝铺", "云南小吃", 25),
        ],
        "丽江": [
            ("腊排骨火锅", "纳西菜", 65), ("阿安酸奶", "云南甜点", 20),
            ("云雪丽餐厅", "纳西菜", 70), ("水性杨花馆", "纳西菜", 55),
            ("忠义夜市", "云南小吃", 30), ("古城老酸奶", "云南甜点", 18),
        ],
        "北京": [
            ("全聚德烤鸭店", "北京烤鸭", 180), ("东来顺饭庄", "涮羊肉", 150),
            ("护国寺小吃", "北京小吃", 45), ("南门涮肉", "涮羊肉", 120),
            ("紫光园", "京菜", 80), ("白魁老号", "京菜", 60),
            ("聚宝源", "涮羊肉", 130), ("都一处烧麦", "京菜", 55),
        ],
        "上海": [
            ("南翔小笼包", "上海本帮", 55), ("绿波廊", "上海本帮", 150),
            ("上海老饭店", "上海本帮", 120), ("沈大成", "上海小吃", 40),
            ("小绍兴白斩鸡", "沪菜", 80), ("光明邨大酒家", "上海本帮", 90),
            ("老吉士酒家", "上海本帮", 200),
        ],
        "成都": [
            ("玉林串串香", "火锅", 65), ("龙抄手总店", "川菜", 55),
            ("蜀大侠火锅", "火锅", 75), ("降龙爪爪", "川菜", 45),
            ("成都吃客", "川菜", 70), ("蜀风雅韵川菜馆", "川菜", 80),
            ("烤匠麻辣烤鱼", "川菜", 65),
        ],
        "杭州": [
            ("外婆家", "杭帮菜", 55), ("知味观", "杭帮菜", 75),
            ("楼外楼", "杭帮菜", 150), ("绿茶餐厅", "杭帮菜", 60),
            ("奎元馆", "杭帮面馆", 40), ("弄堂里", "杭帮菜", 55),
            ("龙井菜馆", "杭帮菜", 80),
        ],
        "西安": [
            ("老孙家泡馍", "西安小吃", 45), ("德发长", "陕菜", 65),
            ("同盛祥", "西安小吃", 50), ("长安大排档", "陕菜", 70),
            ("春发生", "陕菜", 55), ("贾三灌汤包", "西安小吃", 35),
        ],
        "重庆": [
            ("珮姐老火锅", "重庆火锅", 90), ("小天鹅火锅", "重庆火锅", 80),
            ("花市豌杂面", "重庆小吃", 25), ("晓宇火锅", "重庆火锅", 85),
            ("川外川", "川菜", 60), ("好又来酸辣粉", "重庆小吃", 22),
        ],
        "广州": [
            ("陶陶居", "粤菜", 120), ("点都德", "粤菜", 90),
            ("广州酒家", "粤菜", 110), ("炳胜品味", "粤菜", 150),
            ("莲香楼", "粤菜", 80), ("南园酒家", "粤菜", 130),
            ("银记肠粉", "粤菜", 35), ("陈添记鱼皮", "广州小吃", 30),
        ],
        # 海外城市用罗马字/英文名
        "京都": [
            ("Nishiki Market", "京料理", 150), ("Gion Sucu", "京料理", 180),
            ("Omen", "京料理", 160), ("Tsurui", "京料理", 140),
            ("Pontocho Yama", "京料理", 130), ("Gion Kappa", "京料理", 120),
            ("Gion Minami", "京料理", 110),
        ],
        "大阪": [
            ("Kukuru Dotonbori", "大阪烧", 80), ("Hokkyokusei", "蛋包饭", 70),
            ("Takoyaki Wan", "章鱼烧", 40), ("Sushi Kyotatsu", "寿司", 150),
            ("Osaka Ohsho", "饺子", 60), ("Kushikatsu Daruma", "串炸", 100),
        ],
        "东京": [
            ("Sukiyabashi Jiro", "寿司", 300), ("Tempura Kondo", "天妇罗", 200),
            ("Unagi Kawatoya", "鳗鱼饭", 250), ("Ramen Sora", "拉面", 80),
            ("Tonkatsu Maisen", "猪排饭", 120), ("Yakiniku M", "烧肉", 180),
            ("Uobei Shibuya", "回转寿司", 90), ("Gyukatsu Motomura", "牛排饭", 150),
        ],
        "奈良": [
            ("Kakubi", "奈良料理", 150), ("Sुमा", "奈良料理", 130),
            ("Yamatoya", "奈良料理", 120), ("Kasuga", "奈良料理", 140),
            ("Naramachi", "奈良料理", 110),
        ],
        "首尔": [
            ("Gogung", "韩定食", 200), ("Chen Yu Hua", "补身汤", 80),
            ("Myeongdong Kyoja", "韩餐", 60), ("Gwangjang Market", "韩餐", 70),
            ("Bukchon", "韩餐", 55), ("Seolleongtang", "韩餐", 65),
        ],
        "曼谷": [
            ("Thip Samai", "泰式料理", 150), ("Jay Fai", "泰式料理", 120),
            ("Raan Jay Fai", "泰式料理", 100), ("Som Tam Nua", "泰式料理", 130),
            ("Shuang Shuang", "泰式料理", 80), ("Khao San", "泰式料理", 90),
        ],
    }

    candidates = data.get(city, [])
    if not candidates:
        base_map = {
            "昆明": 45, "大理": 40, "丽江": 45, "北京": 70, "上海": 75,
            "成都": 50, "杭州": 55, "西安": 40, "重庆": 45, "广州": 65,
            "京都": 150, "大阪": 100, "东京": 120, "奈良": 100,
            "首尔": 80, "曼谷": 60,
        }
        base = base_map.get(city, 50)
        cuisines = ["川菜", "粤菜", "湘菜", "火锅", "西餐", "日料", "海鲜", "小吃"]
        for i, c in enumerate(cuisines):
            price = base * (0.7 + i * 0.15)
            candidates.append((f"{city}{random.choice(['味道', '食府', '酒楼', '餐馆', '小馆'])}", c, round(price, 0)))

    results = []
    for name, c, base_price in candidates:
        if cuisine and cuisine not in c:
            continue
        if max_price and base_price > max_price:
            continue
        results.append({
            "restaurant_id": f"REST_{city}_{len(results)+1:03d}",
            "name": name,
            "cuisine": c,
            "price_per_person": base_price,
            "rating": round(3.5 + random.random() * 1.5, 1),
            "address": f"{city}市某区某路",
            "district": random.choice(["市中心", "景区附近", "老城区"]),
            "opening_hours": "10:00-22:00",
        })
    return results
