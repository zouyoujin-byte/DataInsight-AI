# agents/orchestrator.py — 调度 Agent：理解需求，分配任务

from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
import json

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import LLM_MODEL, LLM_BASE_URL, LLM_API_KEY
from tools.data_tools import format_chat_history


def get_orchestrator():
    """获取调度 Agent 的 LLM 实例"""
    return ChatOpenAI(
        model=LLM_MODEL,
        api_key=LLM_API_KEY,
        base_url=LLM_BASE_URL,
        temperature=0,
    )


ORCHESTRATOR_PROMPT = """你是一个数据分析调度员。根据用户的问题，判断需要执行哪些分析步骤。

你可以分配以下任务：
1. "analyze" — 数据分析：统计、聚合、清洗、计算指标
2. "visualize" — 可视化：生成图表（柱状图、折线图、饼图等）
3. "report" — 生成报告：汇总分析结果

请以 JSON 格式返回任务列表，格式如下：
{
    "needs_analysis": true/false,
    "needs_visualization": true/false,
    "needs_report": true/false,
    "analysis_instruction": "具体分析什么",
    "visualization_instruction": "画什么图",
    "reasoning": "你的思考过程"
}

示例：
用户问题: "哪个城市的销售额最高？画个柱状图"
返回: {
    "needs_analysis": true,
    "needs_visualization": true,
    "needs_report": false,
    "analysis_instruction": "按城市分组计算总销售额，找出最高城市",
    "visualization_instruction": "画城市销售额柱状图",
    "reasoning": "用户需要统计分析和可视化，不需要完整报告"
}

用户问题: "帮我全面分析这份数据"
返回: {
    "needs_analysis": true,
    "needs_visualization": true,
    "needs_report": true,
    "analysis_instruction": "全面数据分析：统计摘要、分组分析、相关性分析",
    "visualization_instruction": "生成关键指标的可视化图表",
    "reasoning": "全面分析需要所有步骤"
}

只返回 JSON，不要其他文字。"""


def orchestrate(question: str, data_summary: str, chat_history: list = None, knowledge_context: str = "") -> dict:
    """
    调度 Agent：分析用户需求，返回任务分配

    Args:
        question: 用户的问题
        data_summary: 数据摘要（列名、类型、统计等）
        chat_history: 对话历史，用于理解追问
        knowledge_context: RAG 检索到的业务知识上下文

    Returns:
        任务分配字典
    """
    llm = get_orchestrator()

    # 格式化对话历史
    history_text = format_chat_history(chat_history or [])

    knowledge_text = ""
    if knowledge_context:
        knowledge_text = f"\n业务背景知识：\n{knowledge_context}\n"

    user_msg = f"""{history_text}

数据摘要：
{data_summary}
{knowledge_text}
用户问题：{question}

请分配分析任务："""

    response = llm.invoke([
        SystemMessage(content=ORCHESTRATOR_PROMPT),
        HumanMessage(content=user_msg),
    ])

    # 解析 JSON
    try:
        content = response.content.strip()
        # 处理 markdown 代码块
        if content.startswith("```"):
            content = content.split("\n", 1)[1].rsplit("```", 1)[0].strip()
        plan = json.loads(content)
    except json.JSONDecodeError:
        # 解析失败，默认全做
        plan = {
            "needs_analysis": True,
            "needs_visualization": True,
            "needs_report": True,
            "analysis_instruction": question,
            "visualization_instruction": "生成合适的图表",
            "reasoning": "JSON解析失败，默认执行全部步骤",
        }

    return plan
