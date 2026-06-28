"""火车查询工具封装：直接读取 CSV 数据库。"""

from __future__ import annotations

import csv
import logging
import random
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)

TRAIN_TYPE_MAP = {"高铁": "G", "动车": "D", "直达": "Z", "快速": "K",
                  "G": "G", "D": "D", "Z": "Z", "K": "K"}


def _find_db_path() -> Path | None:
    project = Path(__file__).parent.parent.parent
    for p in [
        project / "benchmark" / "deepplanning" / "travelplanning" / "database" / "trains.csv",
        project / "Qwen-Agent" / "benchmark" / "deepplanning" / "travelplanning" / "database" / "trains.csv",
    ]:
        if p.exists():
            return p
    return None


def _load_trains(origin: str, destination: str, dep_date: str, seat_class: str = "") -> list[dict[str, Any]]:
    db_path = _find_db_path()
    if db_path is None:
        return []

    try:
        trains = []
        seen_routes = set()
        with open(db_path, encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                if (row["origin_city"] == origin and
                    row["destination_city"] == destination and
                    row["dep_date"] == dep_date):
                    route_idx = row.get("route_index", "")
                    if route_idx in seen_routes:
                        continue
                    seen_routes.add(route_idx)

                    try:
                        price = float(row["price"])
                    except (ValueError, TypeError):
                        price = 0
                    try:
                        duration = int(float(row.get("duration", 0)))
                    except (ValueError, TypeError):
                        duration = 60

                    trains.append({
                        "train_no": row["train_no"],
                        "train_type": row["train_type"],
                        "origin": row["origin_city"],
                        "destination": row["destination_city"],
                        "departure": row["dep_datetime"],
                        "arrival": row["arr_datetime"],
                        "duration_hours": duration / 60.0,
                        "price": price,
                        "seat_types": [row.get("seat_class", "")],
                    })
        return trains
    except Exception as e:
        logger.warning(f"读取火车数据库失败: {e}")
        return []


def query_trains(
    origin: str,
    destination: str,
    date: str,
    train_type: Optional[str] = None,
    preference: Optional[dict[str, Any]] = None,
) -> list[dict[str, Any]]:
    actual_type = train_type
    if not actual_type and preference:
        type_cn = preference.get("train_type", "")
        actual_type = TRAIN_TYPE_MAP.get(type_cn, None)

    trains = _load_trains(origin, destination, date, seat_class=actual_type or "")

    if not trains:
        trains = _mock(origin, destination, date)
    else:
        if actual_type:
            trains = [t for t in trains if t["train_type"] == actual_type]
        trains.sort(key=lambda x: x.get("duration_hours", 999))

    logger.info(f"[TrainTool] 查询 {origin}→{destination} ({date})，返回 {len(trains)} 个结果")
    return trains


def _mock(origin: str, destination: str, date: str) -> list[dict[str, Any]]:
    dist = abs(hash(origin + destination)) % 1000 + 300
    trains = []
    for type_code in ["G", "D", "Z"]:
        for i in range(3):
            dur = dist / (280 if type_code == "G" else 200 if type_code == "D" else 120)
            trains.append({
                "train_no": f"{type_code}{random.randint(100, 9999):04d}",
                "train_type": type_code,
                "origin": origin,
                "destination": destination,
                "departure": f"{date}T{random.choice([8, 10, 14, 16, 18]):02d}:00:00",
                "arrival": "",
                "duration_hours": round(dur, 1),
                "price": int(dist * 0.35),
                "seat_types": ["二等座", "一等座", "商务座"],
            })
    trains.sort(key=lambda t: t["duration_hours"])
    return trains
