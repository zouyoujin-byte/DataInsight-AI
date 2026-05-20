# streamlit_app.py — DataInsight AI 前端界面

import streamlit as st
import pandas as pd
import uuid
from pathlib import Path

import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import UPLOAD_DIR, OUTPUT_DIR, KNOWLEDGE_DIR
from tools.data_tools import load_csv, get_data_summary
from tools.rag_tools import build_knowledge_base, has_knowledge_base
from graph import run_analysis

# ─── 页面配置 ───
st.set_page_config(
    page_title="DataInsight AI",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── 初始化 session_state ───
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())
if "messages" not in st.session_state:
    st.session_state.messages = []
if "current_file" not in st.session_state:
    st.session_state.current_file = None
if "df" not in st.session_state:
    st.session_state.df = None


# ─── 侧边栏 ───
with st.sidebar:
    st.title("📊 DataInsight AI")
    st.caption("多 Agent 智能数据分析系统")
    st.divider()

    # CSV 文件上传
    st.subheader("1. 上传数据文件")
    uploaded_csv = st.file_uploader(
        "选择 CSV 文件", type=["csv"],
        help="上传你要分析的数据文件",
    )

    if uploaded_csv:
        file_path = UPLOAD_DIR / uploaded_csv.name
        file_path.write_bytes(uploaded_csv.getvalue())
        st.session_state.current_file = uploaded_csv.name

        try:
            st.session_state.df = load_csv(uploaded_csv.name)
            st.success(f"已加载: {uploaded_csv.name}")
            st.metric("行数", len(st.session_state.df))
            st.metric("列数", len(st.session_state.df.columns))
        except Exception as e:
            st.error(f"文件读取失败: {e}")

    # 已有文件快速选择
    existing_files = list(UPLOAD_DIR.glob("*.csv"))
    if existing_files and not uploaded_csv:
        st.subheader("或选择已有文件")
        file_options = [f.name for f in existing_files]
        selected = st.selectbox("选择文件", file_options)
        if selected:
            st.session_state.current_file = selected
            try:
                st.session_state.df = load_csv(selected)
            except Exception:
                pass

    st.divider()

    # 知识文档上传
    st.subheader("2. 上传业务文档 (可选)")
    st.caption("上传字段说明、业务规则等文档，提升分析准确度")
    uploaded_doc = st.file_uploader(
        "选择文档", type=["txt", "md", "pdf"],
        help="支持 .txt / .md / .pdf 格式",
    )

    if uploaded_doc and st.session_state.current_file:
        doc_path = KNOWLEDGE_DIR / uploaded_doc.name
        doc_path.write_bytes(uploaded_doc.getvalue())
        with st.spinner("正在构建知识库..."):
            result = build_knowledge_base(st.session_state.current_file, doc_path)
        if result["success"]:
            st.success(f"知识库已建立 ({result['chunks']} 个片段)")
        else:
            st.error(f"构建失败: {result['error']}")

    if st.session_state.current_file:
        has_kb = has_knowledge_base(st.session_state.current_file)
        if has_kb:
            st.info("✓ 已关联知识库")

    st.divider()

    # 新建对话
    if st.button("🔄 新建对话", use_container_width=True):
        st.session_state.session_id = str(uuid.uuid4())
        st.session_state.messages = []
        st.rerun()


# ─── 主区域 ───

st.header("💬 数据分析对话")

# 数据预览
if st.session_state.df is not None and st.session_state.current_file:
    with st.expander(f"📋 数据预览: {st.session_state.current_file}", expanded=False):
        st.dataframe(st.session_state.df.head(10), use_container_width=True)

# 显示历史消息
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("charts"):
            for chart in msg["charts"]:
                chart_path = OUTPUT_DIR / chart
                if chart_path.exists():
                    st.image(str(chart_path), caption=chart)
        if msg.get("steps"):
            with st.expander("🔍 分析过程"):
                for step in msg["steps"]:
                    st.markdown(
                        f"**[{step.get('agent', '')}]** "
                        f"{step.get('action', '')}: "
                        f"{step.get('result', '')[:150]}"
                    )

# 输入框
if not st.session_state.current_file:
    st.info("👈 请先在左侧上传或选择一个 CSV 文件")
else:
    if prompt := st.chat_input("输入你的数据分析问题..."):
        # 显示用户消息
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        # 运行分析
        with st.chat_message("assistant"):
            with st.spinner("正在分析中..."):
                result = run_analysis(
                    prompt,
                    st.session_state.current_file,
                    thread_id=st.session_state.session_id,
                )

            if "error" in result:
                st.error(f"分析失败: {result['error']}")
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": f"❌ 分析失败: {result['error']}",
                })
            else:
                # 展示结果
                answer = (result.get("report")
                          or result.get("analysis_output", "分析完成"))
                st.markdown(answer)

                charts = result.get("chart_files", [])
                for chart in charts:
                    chart_path = OUTPUT_DIR / chart
                    if chart_path.exists():
                        st.image(str(chart_path), caption=chart)

                steps = result.get("steps", [])
                if steps:
                    with st.expander("🔍 分析过程"):
                        for step in steps:
                            st.markdown(
                                f"**[{step.get('agent', '')}]** "
                                f"{step.get('action', '')}: "
                                f"{step.get('result', '')[:150]}"
                            )

                # 保存到历史
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer,
                    "charts": charts,
                    "steps": steps,
                })
