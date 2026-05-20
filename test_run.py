# test_run.py — 端到端测试

import sys, os, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from graph import run_analysis

print("=" * 60)
print("DataInsight AI - End-to-End Test")
print("=" * 60)

question = "哪个城市的总销售额最高？画个柱状图"

print(f"\nQuestion: {question}")
print(f"File: sales_data.csv")
print("-" * 60)

result = run_analysis(question, "sales_data.csv")

if "error" in result:
    print(f"ERROR: {result['error']}")
else:
    print("\n=== ANALYSIS OUTPUT ===")
    output = result.get("analysis_output", "")
    print(output[:800] if output else "(no output)")

    print("\n=== CHART FILES ===")
    print(result.get("chart_files", []))

    print("\n=== REPORT (first 600 chars) ===")
    report = result.get("report", "")
    print(report[:600] if report else "(no report)")

    print("\n=== STEPS ===")
    for step in result.get("steps", []):
        print(f"  [{step.get('agent')}] {step.get('action')}: {str(step.get('result'))[:100]}")

    print("\n=== ERRORS ===")
    errors = result.get("errors", [])
    if errors:
        for e in errors:
            print(f"  - {e}")
    else:
        print("  (none)")

print("\n" + "=" * 60)
print("Test complete!")
