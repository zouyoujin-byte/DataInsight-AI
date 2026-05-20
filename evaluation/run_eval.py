# evaluation/run_eval.py — 评测入口脚本

"""
用法：
    python evaluation/run_eval.py              # 运行全部用例
    python evaluation/run_eval.py --quick      # 只跑 easy 难度（快速验证）
    python evaluation/run_eval.py --category aggregation  # 只跑某个分类
    python evaluation/run_eval.py --compare    # 对比有无 RAG 的效果
"""

import sys, os, io, json, argparse
from datetime import datetime
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_cases import TEST_CASES
from evaluator import Evaluator


def print_summary(summary: dict):
    """打印评测摘要"""
    print("\n" + "=" * 60)
    print("  EVALUATION SUMMARY")
    print("=" * 60)
    print(f"  Time:       {summary['timestamp']}")
    print(f"  RAG:        {'Enabled' if summary['use_rag'] else 'Disabled'}")
    print(f"  Total:      {summary['total_cases']} cases")
    print(f"  Passed:     {summary['passed']}")
    print(f"  Failed:     {summary['failed']}")
    print(f"  Pass Rate:  {summary['pass_rate']}%")
    print("-" * 60)
    print(f"  Code Success Rate:    {summary['code_success_rate']}%")
    print(f"  Keyword Accuracy:     {summary['keyword_accuracy']}%")
    print(f"  Chart Success Rate:   {summary['chart_success_rate']}%")
    print("-" * 60)
    print(f"  Avg Latency: {summary['avg_latency']}s")
    print(f"  Min Latency: {summary['min_latency']}s")
    print(f"  Max Latency: {summary['max_latency']}s")

    print("\n  By Category:")
    for cat, stats in summary.get("by_category", {}).items():
        rate = round(stats["passed"] / stats["total"] * 100, 1) if stats["total"] else 0
        print(f"    {cat:20s} {stats['passed']}/{stats['total']} ({rate}%)")

    print("\n  By Difficulty:")
    for diff, stats in summary.get("by_difficulty", {}).items():
        rate = round(stats["passed"] / stats["total"] * 100, 1) if stats["total"] else 0
        print(f"    {diff:20s} {stats['passed']}/{stats['total']} ({rate}%)")

    print("=" * 60)


def print_comparison(summary_no_rag: dict, summary_rag: dict):
    """打印 RAG 对比结果"""
    print("\n" + "=" * 60)
    print("  RAG COMPARISON (Without vs With)")
    print("=" * 60)
    metrics = [
        ("Pass Rate", "pass_rate", "%"),
        ("Code Success", "code_success_rate", "%"),
        ("Keyword Accuracy", "keyword_accuracy", "%"),
        ("Avg Latency", "avg_latency", "s"),
    ]
    for label, key, unit in metrics:
        v1 = summary_no_rag.get(key, 0)
        v2 = summary_rag.get(key, 0)
        diff = v2 - v1
        arrow = "+" if diff > 0 else ""
        print(f"  {label:20s}  {v1}{unit}  →  {v2}{unit}  ({arrow}{diff:.1f}{unit})")
    print("=" * 60)


def save_report(report: dict, label: str = ""):
    """保存评测报告到 JSON 文件"""
    output_dir = Path(__file__).parent / "reports"
    output_dir.mkdir(exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    suffix = f"_{label}" if label else ""
    filename = f"eval_{timestamp}{suffix}.json"
    filepath = output_dir / filename

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print(f"\n  Report saved: {filepath}")
    return filepath


def main():
    parser = argparse.ArgumentParser(description="DataInsight AI Evaluation")
    parser.add_argument("--quick", action="store_true", help="Only run easy cases")
    parser.add_argument("--category", type=str, help="Filter by category")
    parser.add_argument("--compare", action="store_true", help="Compare with/without RAG")
    args = parser.parse_args()

    # 筛选用例
    cases = TEST_CASES
    if args.quick:
        cases = [c for c in cases if c["difficulty"] == "easy"]
        print(f"[Quick mode] Running {len(cases)} easy cases only")
    elif args.category:
        cases = [c for c in cases if c["category"] == args.category]
        print(f"[Category: {args.category}] Running {len(cases)} cases")

    if not cases:
        print("No test cases matched the filter.")
        return

    if args.compare:
        # 对比模式：先跑无 RAG，再跑有 RAG
        print("\n>>> Running WITHOUT RAG...")
        from tools.rag_tools import delete_knowledge_base, build_knowledge_base
        delete_knowledge_base("sales_data.csv")

        eval_no_rag = Evaluator(use_rag=False)
        report_no_rag = eval_no_rag.run_and_report(cases)
        print_summary(report_no_rag["summary"])

        print("\n>>> Running WITH RAG...")
        doc_path = Path(__file__).parent.parent / "knowledge" / "sales_data_业务说明.md"
        if doc_path.exists():
            build_knowledge_base("sales_data.csv", doc_path)

        eval_rag = Evaluator(use_rag=True)
        report_rag = eval_rag.run_and_report(cases)
        print_summary(report_rag["summary"])

        print_comparison(report_no_rag["summary"], report_rag["summary"])
        save_report({"no_rag": report_no_rag, "with_rag": report_rag}, "compare")

    else:
        # 普通模式
        evaluator = Evaluator(use_rag=True)
        report = evaluator.run_and_report(cases)
        print_summary(report["summary"])
        save_report(report)


if __name__ == "__main__":
    main()
