# agents/analyst.py — 数据分析 Agent：执行代码分析数据

from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
import pandas as pd

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import LLM_MODEL, LLM_BASE_URL, LLM_API_KEY, MAX_RETRIES
from tools.safe_exec import SafeExecutor
from tools.data_tools import get_data_summary, format_chat_history


def get_analyst():
    return ChatOpenAI(
        model=LLM_MODEL,
        api_key=LLM_API_KEY,
        base_url=LLM_BASE_URL,
        temperature=0,
    )


ANALYST_PROMPT = """你是一个专业的数据分析师。你的任务是根据分析需求编写 Python 代码来分析数据。

规则：
1. 数据已经加载到变量 `df` 中，是一个 pandas DataFrame
2. 只使用 `pd`（pandas）和 `np`（numpy）进行计算
3. 使用 print() 输出分析结果
4. 不要用 plt 画图（画图由可视化Agent负责）
5. 代码要简洁、有注释
6. 只输出 Python 代码，不要其他文字

示例：
分析需求: "按城市分组计算平均销售额"
```python
# 按城市分组统计
city_stats = df.groupby("城市")["销售额"].agg(["mean", "sum", "count"])
print(city_stats.to_string())

# 找出最高城市
top_city = city_stats["mean"].idxmax()
print(f"\\n平均销售额最高的城市: {top_city}")
```
"""


def analyze(df: pd.DataFrame, instruction: str, chat_history: list = None, max_retries: int = MAX_RETRIES, knowledge_context: str = "") -> dict:
    """
    数据分析 Agent：根据指令生成代码并执行

    Args:
        df: 数据
        instruction: 分析指令
        chat_history: 对话历史，用于理解追问
        max_retries: 代码出错时最大重试次数（自修复）
        knowledge_context: RAG 检索到的业务知识上下文

    Returns:
        {"success": bool, "code": str, "output": str, "error": str|None}
    """
    llm = get_analyst()
    data_info = get_data_summary(df)
    chat_history = chat_history or []

    # 第一次生成代码
    code = _generate_code(llm, instruction, data_info, chat_history, knowledge_context)
    executor = SafeExecutor(df=df)

    # 执行 + 自修复
    for attempt in range(max_retries + 1):
        result = executor.execute(code)

        if result["success"]:
            return {
                "success": True,
                "code": code,
                "output": result["output"],
                "error": None,
            }

        if attempt < max_retries:
            # 自修复：把错误信息喂回 LLM，让它修改代码
            print(f"  [Fix] Code error, attempt {attempt + 1} self-healing...")
            code = _fix_code(llm, code, result["error"], instruction, data_info)
        else:
            return {
                "success": False,
                "code": code,
                "output": result.get("output", ""),
                "error": result["error"],
            }


def _generate_code(llm, instruction: str, data_info: str, chat_history: list = None, knowledge_context: str = "") -> str:
    """让 LLM 生成分析代码"""
    history_text = format_chat_history(chat_history or [])
    context = f"{history_text}\n\n" if history_text else ""
    if knowledge_context:
        context += f"业务背景知识：\n{knowledge_context}\n\n"
    context += f"数据摘要：\n{data_info}\n\n分析需求：{instruction}"

    response = llm.invoke([
        SystemMessage(content=ANALYST_PROMPT),
        HumanMessage(content=context),
    ])

    code = response.content.strip()
    # 提取代码块
    if "```python" in code:
        code = code.split("```python", 1)[1].split("```", 1)[0].strip()
    elif "```" in code:
        code = code.split("```", 1)[1].split("```", 1)[0].strip()
    return code


def _fix_code(llm, old_code: str, error: str, instruction: str, data_info: str) -> str:
    """自修复：把错误信息喂回 LLM，让它修改代码"""
    response = llm.invoke([
        SystemMessage(content=ANALYST_PROMPT),
        HumanMessage(content=f"""数据摘要：
{data_info}

分析需求：{instruction}

之前生成的代码：
```python
{old_code}
```

执行报错：
{error}

请修复代码，只输出修复后的 Python 代码："""),
    ])

    code = response.content.strip()
    if "```python" in code:
        code = code.split("```python", 1)[1].split("```", 1)[0].strip()
    elif "```" in code:
        code = code.split("```", 1)[1].split("```", 1)[0].strip()
    return code
