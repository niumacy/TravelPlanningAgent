#!/usr/bin/env python3
"""从评测结果生成对比图表：柱状图、箱线图等。"""

import json
import csv
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
RESULTS_DIR = PROJECT_ROOT / "results"
FIGURES_DIR = RESULTS_DIR / "figures"

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.font_manager as mfm

    # 尝试设置中文字体
    try:
        plt.rcParams["font.sans-serif"] = ["SimHei", "WenQuanYi Micro Hei", "Noto Sans CJK SC"]
    except Exception:
        pass
    plt.rcParams["axes.unicode_minus"] = False
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False


def load_jsonl(path: Path) -> list:
    results = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                results.append(json.loads(line))
    return results


def plot_score_comparison(
    baseline_path: Path, enhanced_path: Path, output_dir: Path
) -> None:
    """绘制 Baseline vs Enhanced 得分对比柱状图"""
    if not HAS_MATPLOTLIB:
        print("matplotlib 未安装，跳过图表生成")
        return

    baseline = load_jsonl(baseline_path) if baseline_path.exists() else []
    enhanced = load_jsonl(enhanced_path) if enhanced_path.exists() else []

    if not baseline and not enhanced:
        print("没有评测数据，跳过图表生成")
        return

    labels = ["CSScore", "PSScore", "CompScore"]
    b_scores = [
        sum(r.get("css_score", 0) for r in baseline) / max(len(baseline), 1),
        sum(r.get("ps_score", 0) for r in baseline) / max(len(baseline), 1),
        sum(r.get("comp_score", 0) for r in baseline) / max(len(baseline), 1),
    ]
    e_scores = [
        sum(r.get("css_score", 0) for r in enhanced) / max(len(enhanced), 1),
        sum(r.get("ps_score", 0) for r in enhanced) / max(len(enhanced), 1),
        sum(r.get("comp_score", 0) for r in enhanced) / max(len(enhanced), 1),
    ]

    x = range(len(labels))
    width = 0.35

    fig, ax = plt.subplots(figsize=(8, 5))
    bars1 = ax.bar(
        [i - width / 2 for i in x], b_scores, width,
        label="Baseline", color="#4C78A8", alpha=0.85
    )
    bars2 = ax.bar(
        [i + width / 2 for i in x], e_scores, width,
        label="Enhanced", color="#F58518", alpha=0.85
    )

    ax.set_ylabel("Score", fontsize=12)
    ax.set_title("Baseline vs Enhanced: Score Comparison", fontsize=14)
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, fontsize=11)
    ax.legend(fontsize=11)
    ax.set_ylim(0, 1.1)
    ax.grid(axis="y", alpha=0.3)

    # 添加数值标签
    for bar in bars1:
        ax.annotate(f"{bar.get_height():.2f}",
                    xy=(bar.get_x() + bar.get_width() / 2, bar.get_height()),
                    ha="center", va="bottom", fontsize=9)
    for bar in bars2:
        ax.annotate(f"{bar.get_height():.2f}",
                    xy=(bar.get_x() + bar.get_width() / 2, bar.get_height()),
                    ha="center", va="bottom", fontsize=9)

    output_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_dir / "score_comparison.png", dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"图表已保存: {output_dir / 'score_comparison.png'}")


def plot_llm_calls_boxplot(
    baseline_path: Path, enhanced_path: Path, output_dir: Path
) -> None:
    """绘制 LLM 调用次数分布箱线图"""
    if not HAS_MATPLOTLIB:
        return

    baseline = load_jsonl(baseline_path) if baseline_path.exists() else []
    enhanced = load_jsonl(enhanced_path) if enhanced_path.exists() else []

    if not baseline and not enhanced:
        return

    b_calls = [r.get("avg_llm_calls", 0) for r in baseline if r.get("avg_llm_calls")]
    e_calls = [r.get("avg_llm_calls", 0) for r in enhanced if r.get("avg_llm_calls")]

    if not b_calls and not e_calls:
        return

    fig, ax = plt.subplots(figsize=(6, 5))
    bp = ax.boxplot(
        [b_calls, e_calls],
        labels=["Baseline", "Enhanced"],
        patch_artist=True,
    )
    bp["boxes"][0].set_facecolor("#4C78A8")
    bp["boxes"][1].set_facecolor("#F58518")
    ax.set_ylabel("Avg LLM Calls", fontsize=12)
    ax.set_title("LLM Call Efficiency Comparison", fontsize=14)
    ax.grid(axis="y", alpha=0.3)

    output_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_dir / "llm_calls_boxplot.png", dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"图表已保存: {output_dir / 'llm_calls_boxplot.png'}")


def main():
    print("TravelAgent 评测图表生成工具")
    print(f"项目根目录: {PROJECT_ROOT}")

    figures_dir = FIGURES_DIR
    baseline_file = PROJECT_ROOT / "experiments" / "baseline" / "results.jsonl"
    enhanced_file = PROJECT_ROOT / "experiments" / "enhanced" / "results.jsonl"

    if baseline_file.exists() or enhanced_file.exists():
        plot_score_comparison(baseline_file, enhanced_file, figures_dir)
        plot_llm_calls_boxplot(baseline_file, enhanced_file, figures_dir)
    else:
        print("评测结果文件不存在，请先运行评测脚本")
        print(f"  期望 Baseline: {baseline_file}")
        print(f"  期望 Enhanced: {enhanced_file}")


if __name__ == "__main__":
    main()
