# main.py — DataInsight AI FastAPI 入口

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from pathlib import Path
import json
import uuid

import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import UPLOAD_DIR, OUTPUT_DIR, API_HOST, API_PORT, KNOWLEDGE_DIR
from models import AnalysisRequest, AnalysisResponse, AnalysisStep, UploadResponse, KnowledgeUploadResponse
from tools.data_tools import load_csv, get_data_summary
from tools.rag_tools import build_knowledge_base, has_knowledge_base, delete_knowledge_base
from graph import run_analysis, build_graph

app = FastAPI(
    title="DataInsight AI — 多Agent数据分析系统",
    description="基于 LangGraph 的多 Agent 数据分析系统，支持上传 CSV、智能分析、可视化、生成报告",
    version="1.0.0",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 简易会话存储（生产环境用数据库）
sessions = {}


# ─── 文件上传 ───

@app.post("/api/upload", response_model=UploadResponse)
async def upload_file(file: UploadFile = File(...)):
    """上传 CSV 文件"""
    if not file.filename.endswith((".csv", ".CSV")):
        raise HTTPException(status_code=400, detail="只支持 CSV 文件")

    # 保存文件
    file_path = UPLOAD_DIR / file.filename
    contents = await file.read()
    with open(file_path, "wb") as f:
        f.write(contents)

    # 读取预览
    try:
        df = load_csv(file.filename)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"文件读取失败: {e}")

    return UploadResponse(
        filename=file.filename,
        rows=len(df),
        columns=list(df.columns),
        head_data=json.loads(df.head(5).to_json(orient="records", force_ascii=False)),
    )


# ─── 数据分析 ───

@app.post("/api/analyze", response_model=AnalysisResponse)
async def analyze(request: AnalysisRequest):
    """执行数据分析"""
    if not request.filename:
        raise HTTPException(status_code=400, detail="请先上传 CSV 文件")

    file_path = UPLOAD_DIR / request.filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail=f"文件不存在: {request.filename}")

    # 生成会话ID
    session_id = request.session_id or str(uuid.uuid4())

    # 运行分析（用 session_id 作为 thread_id 实现多轮对话记忆）
    result = run_analysis(request.question, request.filename, thread_id=session_id)

    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])

    # 构建响应
    answer = result.get("report") or result.get("analysis_output", "分析完成，但未生成报告")

    steps = []
    for step in result.get("steps", []):
        steps.append(AnalysisStep(
            agent=step.get("agent", ""),
            action=step.get("action", ""),
            result=step.get("result", ""),
        ))

    return AnalysisResponse(
        answer=answer,
        steps=steps,
        charts=result.get("chart_files", []),
        session_id=session_id,
    )


# ─── 流式分析 ───

@app.post("/api/analyze/stream")
async def analyze_stream(request: AnalysisRequest):
    """流式数据分析（SSE）"""
    if not request.filename:
        raise HTTPException(status_code=400, detail="请先上传 CSV 文件")

    def generate():
        yield f"data: {json.dumps({'type': 'status', 'message': '开始分析...'}, ensure_ascii=False)}\n\n"

        try:
            session_id = request.session_id or str(uuid.uuid4())
            result = run_analysis(request.question, request.filename, thread_id=session_id)

            # 逐步推送
            for step in result.get("steps", []):
                yield f"data: {json.dumps({'type': 'step', **step}, ensure_ascii=False)}\n\n"

            # 推送最终结果
            answer = result.get("report") or result.get("analysis_output", "分析完成")
            yield f"data: {json.dumps({'type': 'result', 'answer': answer, 'charts': result.get('chart_files', [])}, ensure_ascii=False)}\n\n"

        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)}, ensure_ascii=False)}\n\n"

        yield "data: [DONE]\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")


# ─── 图表获取 ───

@app.get("/api/charts/{filename}")
async def get_chart(filename: str):
    """获取生成的图表"""
    file_path = OUTPUT_DIR / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="图表不存在")
    return FileResponse(file_path, media_type="image/png")


# ─── 数据预览 ───

@app.get("/api/data/{filename}/preview")
async def data_preview(filename: str, rows: int = 10):
    """预览数据"""
    try:
        df = load_csv(filename)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="文件不存在")

    return {
        "filename": filename,
        "total_rows": len(df),
        "columns": list(df.columns),
        "data": json.loads(df.head(rows).to_json(orient="records", force_ascii=False)),
    }


# ─── 知识文档管理（RAG） ───

@app.post("/api/knowledge/upload", response_model=KnowledgeUploadResponse)
async def upload_knowledge(
    file: UploadFile = File(...),
    csv_filename: str = "sales_data.csv",
):
    """
    上传业务知识文档，关联到指定 CSV 文件。
    支持 .txt / .md / .pdf 格式。
    上传后系统会自动切片、向量化，存入知识库。
    """
    allowed_suffixes = (".txt", ".md", ".pdf")
    if not file.filename.lower().endswith(allowed_suffixes):
        raise HTTPException(status_code=400, detail=f"只支持 {allowed_suffixes} 格式")

    # 保存文档
    file_path = KNOWLEDGE_DIR / file.filename
    contents = await file.read()
    with open(file_path, "wb") as f:
        f.write(contents)

    # 构建知识库
    result = build_knowledge_base(csv_filename, file_path)

    if not result["success"]:
        raise HTTPException(status_code=500, detail=f"知识库构建失败: {result['error']}")

    return KnowledgeUploadResponse(
        filename=file.filename,
        csv_filename=csv_filename,
        chunks=result["chunks"],
        message=f"成功切分为 {result['chunks']} 个知识片段并建立索引",
    )


@app.get("/api/knowledge/{csv_filename}/status")
async def knowledge_status(csv_filename: str):
    """查看某个 CSV 文件是否有关联的知识库"""
    has_kb = has_knowledge_base(csv_filename)
    return {"csv_filename": csv_filename, "has_knowledge_base": has_kb}


@app.delete("/api/knowledge/{csv_filename}")
async def remove_knowledge(csv_filename: str):
    """删除某个 CSV 关联的知识库"""
    deleted = delete_knowledge_base(csv_filename)
    if deleted:
        return {"message": f"已删除 {csv_filename} 的知识库"}
    raise HTTPException(status_code=404, detail="该文件没有关联的知识库")


# ─── 健康检查 ───

@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "DataInsight AI"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=API_HOST, port=API_PORT)
