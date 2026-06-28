"""历史行程持久化（v3 新增）。

用 SQLite 存每次生成的行程，支持：
- 保存（生成完成后自动调用）
- 列出最近 N 条
- 加载单条
- 删除单条
"""

from __future__ import annotations

import json
import sqlite3
import time
from pathlib import Path
from typing import Any


DATA_DIR = Path(__file__).parent.parent.parent / "data"
DATA_DIR.mkdir(exist_ok=True)
DB_PATH = DATA_DIR / "history.db"


def _conn() -> sqlite3.Connection:
    """获取 SQLite 连接（每次调用创建，避免线程问题）。"""
    c = sqlite3.connect(str(DB_PATH), timeout=10)
    c.row_factory = sqlite3.Row
    return c


def init_db() -> None:
    """初始化数据库表。"""
    with _conn() as c:
        c.execute("""
            CREATE TABLE IF NOT EXISTS plans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at REAL NOT NULL,
                title TEXT NOT NULL,
                request TEXT,
                plan_json TEXT NOT NULL,
                total_cost REAL DEFAULT 0,
                duration INTEGER DEFAULT 0,
                destination TEXT
            )
        """)
        c.execute(
            "CREATE INDEX IF NOT EXISTS idx_created_at "
            "ON plans(created_at DESC)"
        )


def save_plan(plan: dict[str, Any], request: str = "") -> int:
    """保存一次行程，返回新 ID。"""
    init_db()
    itinerary = plan.get("itinerary", [])
    destination = plan.get("destination") or plan.get("preferences", {}).get(
        "destination", "未知"
    )
    days = len(itinerary)
    cost = float(plan.get("total_cost", 0) or 0)
    title = f"{destination} {days} 天"

    with _conn() as c:
        cur = c.execute(
            """INSERT INTO plans
               (created_at, title, request, plan_json, total_cost, duration, destination)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                time.time(),
                title,
                request,
                json.dumps(plan, ensure_ascii=False),
                cost,
                days,
                destination,
            ),
        )
        return cur.lastrowid


def list_plans(limit: int = 20) -> list[dict[str, Any]]:
    """列出最近 N 条历史（按时间倒序）。"""
    init_db()
    with _conn() as c:
        rows = c.execute(
            """SELECT id, created_at, title, request,
                      total_cost, duration, destination
               FROM plans
               ORDER BY created_at DESC
               LIMIT ?""",
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]


def load_plan(plan_id: int) -> dict[str, Any] | None:
    """加载指定 ID 的行程。"""
    init_db()
    with _conn() as c:
        row = c.execute(
            "SELECT plan_json FROM plans WHERE id = ?", (plan_id,)
        ).fetchone()
    if not row:
        return None
    try:
        return json.loads(row["plan_json"])
    except (json.JSONDecodeError, KeyError):
        return None


def delete_plan(plan_id: int) -> bool:
    """删除指定行程。返回是否成功删除。"""
    init_db()
    with _conn() as c:
        cur = c.execute("DELETE FROM plans WHERE id = ?", (plan_id,))
        return cur.rowcount > 0


def count_plans() -> int:
    """总数。"""
    init_db()
    with _conn() as c:
        row = c.execute("SELECT COUNT(*) AS n FROM plans").fetchone()
        return row["n"] if row else 0


def format_time_ago(ts: float) -> str:
    """把时间戳格式化为『刚刚 / N 分钟前 / N 小时前 / YYYY-MM-DD』。"""
    diff = time.time() - ts
    if diff < 60:
        return "刚刚"
    if diff < 3600:
        return f"{int(diff // 60)} 分钟前"
    if diff < 86400:
        return f"{int(diff // 3600)} 小时前"
    # 超过 1 天显示日期
    import datetime
    return datetime.datetime.fromtimestamp(ts).strftime("%m-%d %H:%M")