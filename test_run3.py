# test_run3.py — 多轮对话测试（会话记忆）

import sys, os, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from graph import run_analysis

THREAD_ID = "test-session-001"

print("=" * 60)
print("DataInsight AI - Multi-turn Conversation Test")
print("=" * 60)

# ─── 第1轮：简单查询 ───

question1 = "哪个城市的总销售额最高？"
print(f"\n[Turn 1] User: {question1}")
print("-" * 60)

result1 = run_analysis(question1, "sales_data.csv", thread_id=THREAD_ID)

if "error" in result1:
    print(f"ERROR: {result1['error']}")
else:
    output1 = result1.get("analysis_output", "")
    report1 = result1.get("report", "")
    print(f"\n[Turn 1] Assistant: {(report1 or output1)[:300]}")
    print(f"  Charts: {result1.get('chart_files', [])}")
    print(f"  Chat history length: {len(result1.get('chat_history', []))}")

# ─── 第2轮：追问 ───

question2 = "那第二名呢？"
print(f"\n[Turn 2] User: {question2}")
print("-" * 60)

result2 = run_analysis(question2, "sales_data.csv", thread_id=THREAD_ID)

if "error" in result2:
    print(f"ERROR: {result2['error']}")
else:
    output2 = result2.get("analysis_output", "")
    report2 = result2.get("report", "")
    print(f"\n[Turn 2] Assistant: {(report2 or output2)[:300]}")
    print(f"  Charts: {result2.get('chart_files', [])}")
    print(f"  Chat history length: {len(result2.get('chat_history', []))}")

    # 打印完整对话历史
    print(f"\n--- Full Chat History ---")
    for msg in result2.get("chat_history", []):
        role = "User" if msg.get("role") == "user" else "Bot"
        print(f"  [{role}] {msg.get('content', '')[:150]}")

# ─── 第3轮：要求画图 ───

question3 = "帮我画个饼图看看各品类销售额占比"
print(f"\n[Turn 3] User: {question3}")
print("-" * 60)

result3 = run_analysis(question3, "sales_data.csv", thread_id=THREAD_ID)

if "error" in result3:
    print(f"ERROR: {result3['error']}")
else:
    output3 = result3.get("analysis_output", "")
    report3 = result3.get("report", "")
    charts3 = result3.get("chart_files", [])
    print(f"\n[Turn 3] Assistant: {(report3 or output3)[:300]}")
    print(f"  Charts: {charts3}")
    print(f"  Chat history length: {len(result3.get('chat_history', []))}")

    # 打印完整对话历史
    print(f"\n--- Full Chat History ---")
    for msg in result3.get("chat_history", []):
        role = "User" if msg.get("role") == "user" else "Bot"
        print(f"  [{role}] {msg.get('content', '')[:150]}")

print("\n" + "=" * 60)
print("Multi-turn conversation test complete!")
