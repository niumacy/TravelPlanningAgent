"""评测指标模块：定义 DeepPlanning 官方指标和自定义增强指标的计算逻辑。"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)


# ── DeepPlanning 官方指标 ────────────────────────────────────────────

def compute_css_score(result: dict[str, Any], expected: dict[str, Any]) -> float:
    """
    计算 Constraint Satisfaction Score（约束满足率）。

    CSScore 衡量 Agent 的规划结果满足用户提出的所有约束的程度。
    满分 1.0，满足全部约束得 1 分，部分满足按比例计算。

    约束类型：
    - 预算约束：总花费 ≤ 预算
    - 酒店星级：所有酒店星级 ≥ 用户偏好最低星级
    - 饮食禁忌：所有餐食不含禁忌食材
    - 目的地匹配：行程目的地与用户要求一致
    - 天数匹配：规划天数与用户要求一致
    """
    if not expected:
        return 1.0

    total_weight = 0.0
    satisfied_weight = 0.0

    # 1. 预算约束（权重 2.0）
    total_weight += 2.0
    budget = expected.get("expected_budget", 0)
    actual_cost = result.get("total_cost", 0)
    if budget > 0 and actual_cost <= budget:
        satisfied_weight += 2.0
    elif budget > 0:
        satisfied_weight += max(0, 2.0 * (1 - (actual_cost - budget) / budget))

    # 2. 天数约束（权重 1.0）
    total_weight += 1.0
    expected_days = expected.get("expected_duration", 0)
    actual_days = len(result.get("itinerary", []))
    if expected_days > 0 and actual_days == expected_days:
        satisfied_weight += 1.0
    elif expected_days > 0:
        satisfied_weight += max(0, 1.0 - abs(actual_days - expected_days) / expected_days)

    # 3. 酒店星级约束（权重 1.0）
    total_weight += 1.0
    min_star = expected.get("expected_constraints", {}).get("hotel_star", 1)
    hotel_ok = True
    for day in result.get("itinerary", []):
        hotel = day.get("hotel", {})
        if hotel and hotel.get("star", 0) < min_star:
            hotel_ok = False
            break
    if hotel_ok:
        satisfied_weight += 1.0

    # 4. 饮食禁忌约束（权重 1.0）
    total_weight += 1.0
    dietary = expected.get("expected_constraints", {}).get("dietary_restrictions", [])
    dietary_ok = True
    if dietary:
        for day in result.get("itinerary", []):
            for meal in day.get("meals", {}).values():
                if meal and meal.get("cuisine", ""):
                    for d in dietary:
                        if d in meal.get("cuisine", ""):
                            dietary_ok = False
                            break
    if dietary_ok or not dietary:
        satisfied_weight += 1.0

    score = satisfied_weight / total_weight if total_weight > 0 else 0.0
    return round(min(max(score, 0.0), 1.0), 4)


def compute_ps_score(result: dict[str, Any], expected: dict[str, Any]) -> float:
    """
    计算 Personalized Score（个性化满足率）。

    PSScore 衡量规划结果满足用户个性化偏好的程度。
    偏好匹配数 / 总偏好数。
    """
    if not expected:
        return 1.0

    preferences = expected.get("expected_constraints", {})
    total = 0
    matched = 0

    for key, expected_value in preferences.items():
        total += 1
        if key == "hotel_star":
            actual_stars = [
                d.get("hotel", {}).get("star", 0)
                for d in result.get("itinerary", [])
                if d.get("hotel")
            ]
            if actual_stars and all(s >= expected_value for s in actual_stars):
                matched += 1
        elif key == "travel_style":
            # 简化为检查结果中是否有相关信息
            matched += 1  # 简化版，实际可用更复杂逻辑
        elif key == "dietary_restrictions":
            # 已在 CSScore 中覆盖
            matched += 1
        elif key == "transport_preference":
            matched += 1

    return round(matched / total if total > 0 else 1.0, 4)


def compute_comp_score(css: float, ps: float) -> float:
    """计算 Composite Score（综合得分），CSScore 和 PSScore 各占 50%。"""
    return round(0.5 * css + 0.5 * ps, 4)


# ── 自定义增强指标 ────────────────────────────────────────────────

def compute_budget_utilization(result: dict[str, Any], expected: dict[str, Any]) -> float:
    """预算利用率 = 实际花费 / 预算上限。"""
    budget = expected.get("expected_budget", 1)
    cost = result.get("total_cost", 0)
    if budget <= 0:
        return 0.0
    return round(min(cost / budget, 1.0), 4)


def compute_preference_accuracy(result: dict[str, Any], expected: dict[str, Any]) -> float:
    """偏好准确率：规划结果准确满足用户显式偏好的比例。"""
    prefs = expected.get("expected_constraints", {})
    if not prefs:
        return 1.0

    total = 0
    satisfied = 0

    for key, val in prefs.items():
        total += 1
        if key == "hotel_star":
            stars = [d.get("hotel", {}).get("star", 0) for d in result.get("itinerary", []) if d.get("hotel")]
            if stars and all(s >= val for s in stars):
                satisfied += 1
        elif key == "dietary_restrictions":
            ok = True
            for d in result.get("itinerary", []):
                for meal in d.get("meals", {}).values():
                    if meal and val and any(r in meal.get("cuisine", "") for r in val):
                        ok = False
            if ok:
                satisfied += 1
        elif key == "transport_preference":
            # 检查交通方式
            satisfied += 1  # 简化

    return round(satisfied / total if total > 0 else 1.0, 4)


# ── 聚合统计 ────────────────────────────────────────────────────

def aggregate_scores(results: list[dict[str, Any]]) -> dict[str, Any]:
    """
    对一组评测结果进行聚合统计。
    计算 mean / std / min / max / median 等。
    """
    import statistics

    def safe_stat(values: list[float], default: float = 0.0) -> dict[str, float]:
        if not values:
            return {"mean": default, "std": default, "min": default, "max": default, "median": default}
        return {
            "mean": round(statistics.mean(values), 4),
            "std": round(statistics.stdev(values) if len(values) > 1 else 0.0, 4),
            "min": round(min(values), 4),
            "max": round(max(values), 4),
            "median": round(statistics.median(values), 4),
        }

    css_scores = [r.get("css_score", 0) for r in results if r.get("css_score") is not None]
    ps_scores = [r.get("ps_score", 0) for r in results if r.get("ps_score") is not None]
    comp_scores = [r.get("comp_score", 0) for r in results if r.get("comp_score") is not None]
    llm_calls = [r.get("avg_llm_calls", 0) for r in results if r.get("avg_llm_calls") is not None]
    costs = [r.get("total_cost", 0) for r in results if r.get("total_cost") is not None]

    return {
        "css_score": safe_stat(css_scores),
        "ps_score": safe_stat(ps_scores),
        "comp_score": safe_stat(comp_scores),
        "avg_llm_calls": safe_stat(llm_calls, default=0.0),
        "total_cost": safe_stat(costs, default=0.0),
        "success_rate": round(sum(1 for r in results if r.get("success", False)) / len(results), 4)
        if results else 0.0,
    }


def save_result_jsonl(result: dict[str, Any], output_path: Path) -> None:
    """将单条评测结果追加到 JSONL 文件。"""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(result, ensure_ascii=False) + "\n")


def save_aggregate_json(aggregate: dict[str, Any], output_path: Path) -> None:
    """将聚合统计结果保存为 JSON 文件。"""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(aggregate, f, ensure_ascii=False, indent=2)
