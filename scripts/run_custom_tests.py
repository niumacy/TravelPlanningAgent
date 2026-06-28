#!/usr/bin/env python3
"""批量运行自定义测试用例的脚本。"""

import json
import sys
import time
from pathlib import Path
from datetime import datetime

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL
from src.enhanced_agent import EnhancedTravelAgent
from src.preference_agent import PreferenceAgent
from src.evaluation import (
    compute_css_score,
    compute_ps_score,
    compute_comp_score,
    compute_budget_utilization,
    aggregate_scores,
    save_result_jsonl,
)

TEST_DATA_DIR = PROJECT_ROOT / "data" / "custom_queries"
OUTPUT_DIR = PROJECT_ROOT / "experiments" / "custom"
RATE_LIMIT_DELAY = 1.0


def load_test_cases(directory: Path) -> list:
    cases = []
    for json_file in directory.glob("*.json"):
        with open(json_file, "r", encoding="utf-8") as f:
            cases.extend(json.load(f))
    return cases


def evaluate_case(result: dict, expected: dict) -> dict:
    css = compute_css_score(result, expected)
    ps = compute_ps_score(result, expected)
    comp = compute_comp_score(css, ps)
    budget_util = compute_budget_utilization(result, expected)

    return {
        "css_score": css,
        "ps_score": ps,
        "comp_score": comp,
        "budget_utilization": budget_util,
    }


def format_duration(seconds: float) -> str:
    if seconds < 60:
        return f"{seconds:.1f}s"
    return f"{seconds // 60:.0f}m {seconds % 60:.0f}s"


def main():
    print("=" * 60)
    print("  自定义测试用例批量运行脚本")
    print(f"  时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

    if not DEEPSEEK_API_KEY:
        print("错误：请设置 DEEPSEEK_API_KEY 环境变量")
        sys.exit(1)

    from src.api_client import APIClient
    api_client = APIClient(
        api_key=DEEPSEEK_API_KEY,
        base_url=DEEPSEEK_BASE_URL,
        model="deepseek-chat",
    )

    llm_wrapper = type("LLM", (), {
        "chat": lambda self, messages, **kwargs: api_client.chat(
            model="deepseek-chat", messages=messages, **kwargs
        )
    })()

    agent = EnhancedTravelAgent(llm=llm_wrapper)
    test_cases = load_test_cases(TEST_DATA_DIR)

    print(f"\n加载了 {len(test_cases)} 个测试用例\n")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = OUTPUT_DIR / f"run_{timestamp}"
    run_dir.mkdir(exist_ok=True)

    results_all = []
    total_start = time.time()

    for i, case in enumerate(test_cases, 1):
        print(f"[{i}/{len(test_cases)}] 运行: {case['id']} — {case['query'][:40]}...")

        case_start = time.time()
        try:
            result = agent.plan(case["query"])
            elapsed = time.time() - case_start

            scores = evaluate_case(result, case)

            case_result = {
                "case_id": case["id"],
                "query": case["query"],
                "difficulty": case.get("difficulty", "unknown"),
                "status": "success",
                "elapsed_seconds": round(elapsed, 1),
                "total_cost": result.get("total_cost", 0),
                "num_days_planned": len(result.get("itinerary", [])),
                "css_score": scores["css_score"],
                "ps_score": scores["ps_score"],
                "comp_score": scores["comp_score"],
                "budget_utilization": scores["budget_utilization"],
                "warnings": result.get("constraint_check", {}).get("warnings", []),
            }
            print(f"  ✓ 完成，耗时 {format_duration(elapsed)}，CSScore: {scores['css_score']:.3f}")

        except Exception as e:
            elapsed = time.time() - case_start
            case_result = {
                "case_id": case["id"],
                "query": case["query"],
                "difficulty": case.get("difficulty", "unknown"),
                "status": "error",
                "elapsed_seconds": round(elapsed, 1),
                "error": str(e),
            }
            print(f"  ✗ 失败: {e}")

        results_all.append(case_result)
        save_result_jsonl(case_result, run_dir / "results.jsonl")
        time.sleep(RATE_LIMIT_DELAY)

    total_elapsed = time.time() - total_start

    # 汇总报告
    import csv
    csv_path = run_dir / "summary.csv"
    fieldnames = ["case_id", "difficulty", "status", "elapsed_seconds",
                  "css_score", "ps_score", "comp_score", "budget_utilization",
                  "total_cost", "num_days_planned"]
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(results_all)

    success_cases = [r for r in results_all if r["status"] == "success"]

    print("\n" + "=" * 60)
    print("  运行结果汇总")
    print("=" * 60)
    print(f"  总用例数：{len(test_cases)}")
    print(f"  成功：{len(success_cases)}，失败：{len(test_cases) - len(success_cases)}")
    print(f"  总耗时：{format_duration(total_elapsed)}")

    if success_cases:
        agg = aggregate_scores(success_cases)
        print(f"\n  成功案例平均 CSScore: {agg['css_score']['mean']:.3f}")
        print(f"  成功案例平均 PSScore: {agg['ps_score']['mean']:.3f}")
        print(f"  成功案例平均 CompScore: {agg['comp_score']['mean']:.3f}")
        print(f"  成功率: {agg['success_rate']*100:.1f}%")

    print(f"\n  详细结果：{run_dir / 'results.jsonl'}")
    print(f"  汇总表格：{csv_path}")
    print("=" * 60)


if __name__ == "__main__":
    main()
