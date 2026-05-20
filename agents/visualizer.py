# agents/visualizer.py — 可视化 Agent：生成图表

from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from datetime import datetime

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import LLM_MODEL, LLM_BASE_URL, LLM_API_KEY, OUTPUT_DIR, MAX_RETRIES
from tools.safe_exec import SafeExecutor
from tools.data_tools import get_data_summary, format_chat_history

# 中文字体
plt.rcParams["font.sans-serif"] = ["SimHei", "Microsoft YaHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def get_visualizer():
    return ChatOpenAI(
        model=LLM_MODEL,
        api_key=LLM_API_KEY,
        base_url=LLM_BASE_URL,
        temperature=0,
    )


VISUALIZER_PROMPT = """你是一个数据可视化专家。根据需求编写 matplotlib 代码生成图表。

规则：
1. 数据在变量 `df` 中，是 pandas DataFrame
2. 可用库：`pd`(pandas)、`plt`(matplotlib.pyplot)、`np`(numpy)
3. 必须用 plt.savefig() 保存图表，保存路径用变量 save_path
4. 图表要有标题、坐标轴标签
5. 中文字体已配置，直接用中文即可
6. 只输出 Python 代码，不要其他文字

示例：
```python
plt.figure(figsize=(10, 6))
city_sales = df.groupby("城市")["销售额"].sum().sort_values(ascending=False)
city_sales.plot(kind="bar", color="steelblue")
plt.title("各城市销售额")
plt.xlabel("城市")
plt.ylabel("销售额")
plt.xticks(rotation=45)
plt.tight_layout()
plt.savefig(save_path, dpi=150, bbox_inches="tight")
plt.close()
print("图表已保存")
```
"""


def visualize(df: pd.DataFrame, instruction: str, analysis_output: str = "", chat_history: list = None, max_retries: int = MAX_RETRIES, knowledge_context: str = "") -> dict:
    """
    可视化 Agent：根据指令生成图表代码并执行

    Returns:
        {"success": bool, "chart_file": str|None, "code": str, "error": str|None}
    """
    llm = get_visualizer()
    data_info = get_data_summary(df)

    # 生成图表文件名
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    chart_filename = f"chart_{timestamp}.png"
    save_path = str(OUTPUT_DIR / chart_filename)

    # 生成代码
    code = _generate_code(llm, instruction, data_info, analysis_output, chat_history, knowledge_context)

    # 执行（传入 df 和 save_path）
    executor = SafeExecutor(df=df, save_path=save_path)

    for attempt in range(max_retries + 1):
        result = executor.execute(code)

        if result["success"]:
            saved = (OUTPUT_DIR / chart_filename).exists()
            return {
                "success": True,
                "chart_file": chart_filename if saved else None,
                "code": code,
                "error": None,
            }

        if attempt < max_retries:
            print(f"  [Fix] Visualization code error, attempt {attempt + 1} self-healing...")
            code = _fix_code(llm, code, result["error"], instruction, data_info)
        else:
            return {
                "success": False,
                "chart_file": None,
                "code": code,
                "error": result["error"],
            }


def _generate_code(llm, instruction: str, data_info: str, analysis_output: str = "", chat_history: list = None, knowledge_context: str = "") -> str:
    history_text = format_chat_history(chat_history or [])
    context = f"{history_text}\n\n" if history_text else ""
    if knowledge_context:
        context += f"业务背景知识：\n{knowledge_context}\n\n"
    context += f"数据摘要：\n{data_info}\n\n可视化需求：{instruction}"
    if analysis_output:
        context += f"\n\n前序分析结果：\n{analysis_output[:1000]}"

    response = llm.invoke([
        SystemMessage(content=VISUALIZER_PROMPT),
        HumanMessage(content=context),
    ])

    code = response.content.strip()
    if "```python" in code:
        code = code.split("```python", 1)[1].split("```", 1)[0].strip()
    elif "```" in code:
        code = code.split("```", 1)[1].split("```", 1)[0].strip()
    return code


def _fix_code(llm, old_code: str, error: str, instruction: str, data_info: str) -> str:
    response = llm.invoke([
        SystemMessage(content=VISUALIZER_PROMPT),
        HumanMessage(content=f"""数据摘要：
{data_info}

可视化需求：{instruction}

之前代码：
```python
{old_code}
```

报错：{error}

请修复，只输出修复后的代码："""),
    ])

    code = response.content.strip()
    if "```python" in code:
        code = code.split("```python", 1)[1].split("```", 1)[0].strip()
    elif "```" in code:
        code = code.split("```", 1)[1].split("```", 1)[0].strip()
    return code
