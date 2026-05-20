# graph.py — LangGraph 多 Agent 状态图（带会话记忆）

"""
════════════════════════════════════════════════════════
 多 Agent 数据分析工作流（支持多轮对话）
════════════════════════════════════════════════════════

 图结构：

  [START] → [orchestrate] → [analyze] ──┬→ [visualize] ──┬→ [report] → [update_history] → [END]
                                         │                │
                                         │                └→ [update_history] → [END]
                                         │
                                         └→ [report] → [update_history] → [END]

                                         └→ [update_history] → [END]

 会话记忆：
  - 同一个 thread_id 的多次请求共享状态（MemorySaver）
  - chat_history 记录完整对话，Agent 能看到上下文
  - 用户可以追问，如"那第二呢？""再画个饼图"

════════════════════════════════════════════════════════
"""

from typing import TypedDict, Annotated, Literal
from operator import add
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from agents.orchestrator import orchestrate
from agents.analyst import analyze
from agents.visualizer import visualize
from agents.reporter import generate_report
from tools.data_tools import load_csv, get_data_summary, format_chat_history
from tools.rag_tools import query_knowledge, has_knowledge_base
from config import UPLOAD_DIR

import pandas as pd


# ══════════════════════════════════
# 1. 定义多 Agent 共享状态
# ══════════════════════════════════

class DataInsightState(TypedDict):
    # 输入
    question: str                       # 用户问题
    filename: str                       # CSV 文件名
    # 数据
    df_info: str                        # 数据摘要（JSON字符串）
    # RAG 知识上下文
    knowledge_context: str              # 从知识库检索到的相关业务背景
    # 会话记忆
    chat_history: Annotated[list, add]  # 对话历史（追加）
    # 调度结果
    plan: dict                          # 调度Agent的任务分配
    # 分析结果
    analysis_code: str                  # 分析Agent生成的代码
    analysis_output: str                # 分析Agent的输出
    analysis_success: bool              # 分析是否成功
    # 可视化结果
    chart_files: list                   # 生成的图表文件名列表
    visualization_code: str             # 可视化Agent生成的代码
    visualization_success: bool         # 可视化是否成功
    # 报告结果
    report: str                         # 最终报告
    # 过程记录
    steps: Annotated[list, add]         # 执行步骤记录
    errors: Annotated[list, add]        # 错误记录


# ══════════════════════════════════
# 2. 定义节点函数
# ══════════════════════════════════

def orchestrate_node(state: DataInsightState) -> dict:
    """调度节点：分析需求，分配任务"""
    print("\n[Orchestrator] Analyzing request...")
    chat_history = state.get("chat_history", [])
    knowledge_context = state.get("knowledge_context", "")
    plan = orchestrate(state["question"], state.get("df_info", ""), chat_history, knowledge_context)
    print(f"  [Plan] analysis={plan.get('needs_analysis')}, "
          f"viz={plan.get('needs_visualization')}, report={plan.get('needs_report')}")
    print(f"  [Reasoning] {plan.get('reasoning', '')[:100]}")

    return {
        "plan": plan,
        "steps": [{
            "agent": "orchestrator",
            "action": "任务分配",
            "result": f"分析={plan.get('needs_analysis')}, 可视化={plan.get('needs_visualization')}, 报告={plan.get('needs_report')}",
        }],
    }


def analyze_node(state: DataInsightState) -> dict:
    """分析节点：执行数据分析代码"""
    plan = state.get("plan", {})
    instruction = plan.get("analysis_instruction", state["question"])
    chat_history = state.get("chat_history", [])
    knowledge_context = state.get("knowledge_context", "")

    print(f"\n[Analyst] {instruction[:50]}...")

    # 加载数据
    try:
        df = load_csv(state["filename"])
    except FileNotFoundError as e:
        return {
            "analysis_success": False,
            "analysis_output": "",
            "analysis_code": "",
            "errors": [f"文件加载失败: {e}"],
        }

    # 执行分析
    result = analyze(df, instruction, chat_history, knowledge_context=knowledge_context)

    if result["success"]:
        print(f"  [OK] Analysis done, output length: {len(result['output'])}")
        return {
            "analysis_success": True,
            "analysis_output": result["output"],
            "analysis_code": result["code"],
            "steps": [{"agent": "analyst", "action": "数据分析", "result": result["output"][:200]}],
        }
    else:
        print(f"  [FAIL] Analysis error: {result['error']}")
        return {
            "analysis_success": False,
            "analysis_output": result.get("output", ""),
            "analysis_code": result.get("code", ""),
            "errors": [f"分析失败: {result['error']}"],
            "steps": [{"agent": "analyst", "action": "数据分析", "result": f"失败: {result['error']}"}],
        }


def visualize_node(state: DataInsightState) -> dict:
    """可视化节点：生成图表"""
    plan = state.get("plan", {})
    instruction = plan.get("visualization_instruction", "生成合适的图表")
    analysis_output = state.get("analysis_output", "")
    chat_history = state.get("chat_history", [])
    knowledge_context = state.get("knowledge_context", "")

    print(f"\n[Visualizer] {instruction[:50]}...")

    try:
        df = load_csv(state["filename"])
    except FileNotFoundError as e:
        return {
            "visualization_success": False,
            "chart_files": [],
            "visualization_code": "",
            "errors": [f"文件加载失败: {e}"],
        }

    result = visualize(df, instruction, analysis_output, chat_history, knowledge_context=knowledge_context)

    if result["success"]:
        chart_file = result.get("chart_file")
        chart_files = [chart_file] if chart_file else []
        print(f"  [OK] Visualization done, charts: {chart_files}")
        return {
            "visualization_success": True,
            "chart_files": chart_files,
            "visualization_code": result["code"],
            "steps": [{"agent": "visualizer", "action": "生成图表", "result": f"图表: {chart_files}"}],
        }
    else:
        print(f"  [FAIL] Visualization error: {result['error']}")
        return {
            "visualization_success": False,
            "chart_files": [],
            "visualization_code": result.get("code", ""),
            "errors": [f"可视化失败: {result['error']}"],
            "steps": [{"agent": "visualizer", "action": "生成图表", "result": f"失败: {result['error']}"}],
        }


def report_node(state: DataInsightState) -> dict:
    """报告节点：生成最终报告"""
    print("\n[Reporter] Generating report...")
    chat_history = state.get("chat_history", [])
    knowledge_context = state.get("knowledge_context", "")

    report = generate_report(
        question=state["question"],
        data_summary=state.get("df_info", ""),
        analysis_output=state.get("analysis_output", ""),
        chart_files=state.get("chart_files", []),
        chat_history=chat_history,
        knowledge_context=knowledge_context,
    )

    print(f"  [OK] Report done, length: {len(report)}")

    return {
        "report": report,
        "steps": [{"agent": "reporter", "action": "生成报告", "result": report[:200]}],
    }


def update_history_node(state: DataInsightState) -> dict:
    """记忆节点：将助手回复记录到对话历史"""
    answer = state.get("report") or state.get("analysis_output", "")
    return {
        "chat_history": [{"role": "assistant", "content": answer[:500]}],
    }


# ══════════════════════════════════
# 3. 路由函数
# ══════════════════════════════════

def route_after_analysis(state: DataInsightState) -> str:
    """分析完成后：是否需要可视化？"""
    plan = state.get("plan", {})
    if plan.get("needs_visualization", False):
        return "visualize"
    elif plan.get("needs_report", False):
        return "report"
    return "update_history"


def route_after_visualization(state: DataInsightState) -> str:
    """可视化完成后：是否需要报告？"""
    plan = state.get("plan", {})
    if plan.get("needs_report", False):
        return "report"
    return "update_history"


# ══════════════════════════════════
# 4. 构建状态图（带记忆）
# ══════════════════════════════════

# 全局 MemorySaver — 同一进程内共享，支持多轮对话
_memory = MemorySaver()
_app = None


def build_graph():
    """
    构建多 Agent 数据分析工作流图（带会话记忆）
    """
    graph = StateGraph(DataInsightState)

    # 添加节点
    graph.add_node("orchestrate", orchestrate_node)
    graph.add_node("analyze", analyze_node)
    graph.add_node("visualize", visualize_node)
    graph.add_node("report", report_node)
    graph.add_node("update_history", update_history_node)

    # 设置入口
    graph.set_entry_point("orchestrate")

    # 调度后 → 分析（始终先分析）
    graph.add_edge("orchestrate", "analyze")

    # 分析后 → 可视化 or 报告 or 记录历史
    graph.add_conditional_edges(
        "analyze",
        route_after_analysis,
        {"visualize": "visualize", "report": "report", "update_history": "update_history"},
    )

    # 可视化后 → 报告 or 记录历史
    graph.add_conditional_edges(
        "visualize",
        route_after_visualization,
        {"report": "report", "update_history": "update_history"},
    )

    # 报告后 → 记录历史
    graph.add_edge("report", "update_history")

    # 记录历史 → 结束
    graph.add_edge("update_history", END)

    return graph.compile(checkpointer=_memory)


def get_app():
    """获取单例 App（同一个 MemorySaver 跨请求共享）"""
    global _app
    if _app is None:
        _app = build_graph()
    return _app


# ══════════════════════════════════
# 5. 便捷接口
# ══════════════════════════════════

def run_analysis(question: str, filename: str, thread_id: str = "default") -> dict:
    """
    运行分析流程（支持多轮对话）

    Args:
        question: 用户问题
        filename: CSV 文件名
        thread_id: 会话ID，同一会话共享历史记忆

    Returns:
        完整的分析状态（包含报告、图表等）
    """
    app = get_app()
    config = {"configurable": {"thread_id": thread_id}}

    # 检查是否已有会话状态
    checkpoint = app.get_state(config)
    is_new = not checkpoint.values

    # 准备状态更新
    state_update = {
        "question": question,
        "filename": filename,
        "chat_history": [{"role": "user", "content": question}],
    }

    if is_new:
        # 新会话：需要完整初始状态
        try:
            df = load_csv(filename)
            df_info = get_data_summary(df)
        except Exception as e:
            return {"error": f"数据加载失败: {e}"}

        # RAG：检索关联的业务知识
        knowledge_context = ""
        if has_knowledge_base(filename):
            knowledge_context = query_knowledge(filename, question)
            if knowledge_context:
                print(f"  [RAG] Retrieved knowledge context ({len(knowledge_context)} chars)")

        state_update.update({
            "df_info": df_info,
            "knowledge_context": knowledge_context,
            "plan": {},
            "analysis_code": "",
            "analysis_output": "",
            "analysis_success": False,
            "chart_files": [],
            "visualization_code": "",
            "visualization_success": False,
            "report": "",
            "steps": [],
            "errors": [],
        })
    else:
        # 已有会话：仅检索知识（问题变了，相关知识可能不同）
        knowledge_context = ""
        if has_knowledge_base(filename):
            knowledge_context = query_knowledge(filename, question)
        state_update["knowledge_context"] = knowledge_context

    # 运行
    result = app.invoke(state_update, config=config)
    return result
