# agents/reporter.py — 报告 Agent：汇总分析结果生成报告

from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import LLM_MODEL, LLM_BASE_URL, LLM_API_KEY
from tools.data_tools import format_chat_history


def get_reporter():
    return ChatOpenAI(
        model=LLM_MODEL,
        api_key=LLM_API_KEY,
        base_url=LLM_BASE_URL,
        temperature=0.3,  # 报告需要一些创造性
    )


REPORTER_PROMPT = """你是一个数据分析报告撰写专家。根据分析结果和图表，撰写一份专业的数据分析报告。

报告格式：
## 数据分析报告

### 核心发现
（最重要的 2-3 个发现）

### 详细分析
（按主题展开，引用具体数据）

### 建议
（基于数据分析给出可操作的建议）

### 数据概况
（数据集的基本信息）

要求：
1. 语言简洁专业
2. 引用具体数字
3. 结论要有数据支撑
4. 如果有图表，在相关位置标注 [图表: xxx.png]
"""


def generate_report(
    question: str,
    data_summary: str,
    analysis_output: str = "",
    chart_files: list = None,
    chat_history: list = None,
    knowledge_context: str = "",
) -> str:
    """
    报告 Agent：汇总所有结果，生成最终报告

    Args:
        question: 用户原始问题
        data_summary: 数据摘要
        analysis_output: 分析Agent的输出
        chart_files: 可视化Agent生成的图表文件名
        chat_history: 对话历史
        knowledge_context: RAG 检索到的业务知识上下文

    Returns:
        报告文本
    """
    llm = get_reporter()

    chart_info = ""
    if chart_files:
        chart_info = "生成的图表：\n" + "\n".join(f"- {f}" for f in chart_files)

    history_text = format_chat_history(chat_history or [])

    knowledge_text = ""
    if knowledge_context:
        knowledge_text = f"\n业务背景知识：\n{knowledge_context}\n"

    context = f"""{history_text}

用户问题：{question}
{knowledge_text}
数据概况：
{data_summary}

分析结果：
{analysis_output or "未执行分析"}

{chart_info}

请撰写分析报告："""

    response = llm.invoke([
        SystemMessage(content=REPORTER_PROMPT),
        HumanMessage(content=context),
    ])

    return response.content
