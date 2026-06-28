"""位置搜索工具封装：直接读取 CSV 数据库。"""

from __future__ import annotations

import csv
import logging
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


def _find_db_path() -> Path | None:
    project = Path(__file__).parent.parent.parent
    for p in [
        project / "benchmark" / "deepplanning" / "travelplanning" / "database" / "location_db.csv",
        project / "Qwen-Agent" / "benchmark" / "deepplanning" / "travelplanning" / "database" / "location_db.csv",
    ]:
        if p.exists():
            return p
    return None


def location_search(keyword: str) -> dict[str, Any]:
    db_path = _find_db_path()
    if db_path is not None:
        try:
            with open(db_path, encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    if row["poi_name"] == keyword:
                        return {
                            "keyword": keyword,
                            "latitude": row["latitude"],
                            "longitude": row["longitude"],
                            "address": row["poi_name"],
                            "poi_type": row.get("poi_type", ""),
                        }
        except Exception as e:
            logger.warning(f"读取位置数据库失败: {e}")

    return {
        "keyword": keyword,
        "latitude": 25.0408,
        "longitude": 102.7129,
        "address": f"{keyword}附近",
        "poi_type": "",
    }
