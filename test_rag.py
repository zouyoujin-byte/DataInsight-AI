# test_rag.py — RAG 知识检索功能测试

import sys, os, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pathlib import Path
from tools.rag_tools import (
    load_document, chunk_document, build_knowledge_base,
    query_knowledge, has_knowledge_base, delete_knowledge_base,
)

print("=" * 60)
print("DataInsight AI - RAG Knowledge Base Test")
print("=" * 60)

# ─── 1. 测试文档加载 ───
print("\n[Step 1] Loading document...")
doc_path = Path("knowledge/sales_data_业务说明.md")
text = load_document(doc_path)
print(f"  Document: {doc_path.name}")
print(f"  Length: {len(text)} chars")

# ─── 2. 测试文档切片 ───
print("\n[Step 2] Chunking document...")
chunks = chunk_document(text)
print(f"  Chunks: {len(chunks)}")
for i, chunk in enumerate(chunks):
    print(f"  Chunk {i+1}: {len(chunk)} chars")

# ─── 3. 构建知识库 ───
print("\n[Step 3] Building knowledge base...")
result = build_knowledge_base("sales_data.csv", doc_path)
print(f"  Success: {result['success']}")
print(f"  Chunks indexed: {result['chunks']}")
if result['error']:
    print(f"  Error: {result['error']}")

# ─── 4. 检查知识库状态 ───
print("\n[Step 4] Checking knowledge base status...")
print(f"  sales_data.csv has KB: {has_knowledge_base('sales_data.csv')}")
print(f"  employee_data.csv has KB: {has_knowledge_base('employee_data.csv')}")

# ─── 5. 测试知识检索 ───
print("\n[Step 5] Querying knowledge base...")
queries = [
    "VIP客户的定义是什么",
    "哪些是重点城市",
    "旺季是什么时候",
]
for q in queries:
    print(f"\n  Query: {q}")
    result = query_knowledge("sales_data.csv", q)
    if result:
        print(f"  Retrieved ({len(result)} chars):")
        # 只显示前200字符
        print(f"    {result[:200]}...")
    else:
        print("  (no results)")

print("\n" + "=" * 60)
print("RAG test complete!")
