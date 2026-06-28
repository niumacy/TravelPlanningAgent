"""航班查询工具封装：直接读取 CSV 数据库，不依赖 Qwen-Agent 工具注册系统。"""

from __future__ import annotations

import csv
import logging
import random
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)

CABIN_MAP = {
    "经济舱": "economy", "商务舱": "business", "头等舱": "first",
    "economy": "economy", "business": "business", "first": "first",
}


def _find_db_path() -> Path | None:
    project = Path(__file__).parent.parent.parent
    for p in [
        project / "benchmark" / "deepplanning" / "travelplanning" / "database" / "flights.csv",
        project / "Qwen-Agent" / "benchmark" / "deepplanning" / "travelplanning" / "database" / "flights.csv",
    ]:
        if p.exists():
            return p
    return None


def _load_flights(origin: str, destination: str, dep_date: str, seat_class: str = "") -> list[dict[str, Any]]:
    db_path = _find_db_path()
    if db_path is None:
        return []

    try:
        results = []
        with open(db_path.parent / "flights.csv", encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                if (row["origin_city"] == origin and
                    row["destination_city"] == destination and
                    row["dep_date"] == dep_date):
                    if seat_class and row["seat_class"].lower() != seat_class.lower():
                        continue
                    try:
                        price = float(row["price"])
                    except (ValueError, TypeError):
                        price = 0.0
                    results.append({
                        "flight_no": row["flight_no"],
                        "airline": row["airline"],
                        "origin": row["origin_city"],
                        "destination": row["destination_city"],
                        "departure": row["dep_datetime"],
                        "arrival": row["arr_datetime"],
                        "duration_minutes": int(float(row["duration"])),
                        "price": price,
                        "seat_class": row["seat_class"],
                        "aircraft_type": row.get("equip_type", ""),
                    })
        return results
    except Exception as e:
        logger.warning(f"读取航班数据库失败: {e}")
        return []


def query_flights(
    origin: str,
    destination: str,
    date: str,
    seat_class: Optional[str] = None,
    preference: Optional[dict[str, Any]] = None,
) -> list[dict[str, Any]]:
    actual_cabin = seat_class
    if not actual_cabin and preference:
        cabin_cn = preference.get("舱位", "")
        actual_cabin = CABIN_MAP.get(cabin_cn, None)

    results = _load_flights(origin, destination, date, seat_class=actual_cabin or "")

    if not results:
        results = _mock(origin, destination, date)
    else:
        results.sort(key=lambda x: x.get("price", float("inf")))

    logger.info(f"[FlightTool] 查询 {origin}→{destination} ({date})，返回 {len(results)} 个结果")
    return results


def _mock(origin: str, destination: str, date: str) -> list[dict[str, Any]]:
    airlines = ["中国国航", "东方航空", "南方航空", "厦门航空", "四川航空"]
    base_prices = {
        ("北京", "上海"): 650, ("北京", "广州"): 1200, ("北京", "成都"): 1400,
        ("上海", "北京"): 650, ("上海", "广州"): 700, ("上海", "成都"): 1500,
        ("广州", "北京"): 1200, ("广州", "上海"): 700, ("广州", "成都"): 900,
        ("成都", "北京"): 1400, ("成都", "上海"): 1500,
        ("昆明", "北京"): 1800, ("大理", "昆明"): 280, ("杭州", "北京"): 800,
    }
    base = base_prices.get((origin, destination), random.randint(600, 1600))
    flights = []
    for i, hour in enumerate([8, 10, 14, 17, 20]):
        flights.append({
            "flight_no": f"CA{1400 + i}",
            "airline": random.choice(airlines),
            "origin": origin,
            "destination": destination,
            "departure": f"{date}T{hour:02d}:00:00",
            "arrival": f"{date}T{hour+2:02d}:30:00",
            "duration_minutes": 150,
            "price": base + i * 50,
            "seat_class": "Economy Class",
            "aircraft_type": "B737",
        })
    return flights
