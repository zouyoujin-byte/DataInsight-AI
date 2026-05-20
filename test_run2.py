# test_run2.py -- test with full report

import sys, os, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from graph import run_analysis

print("=" * 60)
print("DataInsight AI - Full Report Test")
print("=" * 60)

question = "帮我全面分析这份数据，包括各城市销售情况、品类分布、VIP客户占比，并生成完整报告"

print(f"\nQuestion: {question}")
print(f"File: sales_data.csv")
print("-" * 60)

result = run_analysis(question, "sales_data.csv")

if "error" in result:
    print(f"ERROR: {result['error']}")
else:
    print("\n=== ANALYSIS OUTPUT (first 500 chars) ===")
    output = result.get("analysis_output", "")
    print(output[:500] if output else "(no output)")

    print("\n=== CHART FILES ===")
    print(result.get("chart_files", []))

    print("\n=== REPORT (first 800 chars) ===")
    report = result.get("report", "")
    print(report[:800] if report else "(no report)")

    print("\n=== STEPS ===")
    for step in result.get("steps", []):
        print(f"  [{step.get('agent')}] {step.get('action')}: {str(step.get('result'))[:80]}")

    print("\n=== ERRORS ===")
    errors = result.get("errors", [])
    if errors:
        for e in errors:
            print(f"  - {e}")
    else:
        print("  (none)")

print("\n" + "=" * 60)
print("Full report test complete!")
