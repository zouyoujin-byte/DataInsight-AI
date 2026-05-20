# models.py — Pydantic 数据模型

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class AnalysisRequest(BaseModel):
    """数据分析请求"""
    question: str = Field(..., description="用户的数据分析问题", min_length=1)
    filename: Optional[str] = Field(None, description="已上传的CSV文件名")
    session_id: Optional[str] = Field(None, description="会话ID（多轮对话用）")


class AnalysisStep(BaseModel):
    """分析过程的单步记录"""
    agent: str = Field(..., description="执行该步骤的Agent名称")
    action: str = Field(..., description="执行的操作")
    result: str = Field(..., description="操作结果摘要")
    timestamp: datetime = Field(default_factory=datetime.now)


class AnalysisResponse(BaseModel):
    """数据分析响应"""
    answer: str = Field(..., description="最终分析回答")
    steps: list[AnalysisStep] = Field(default_factory=list, description="分析过程步骤")
    charts: list[str] = Field(default_factory=list, description="生成的图表文件名")
    session_id: str = Field(..., description="会话ID")


class UploadResponse(BaseModel):
    """文件上传响应"""
    filename: str
    rows: int
    columns: list[str]
    head_data: list[dict]  # 前5行数据预览


class KnowledgeUploadResponse(BaseModel):
    """知识文档上传响应"""
    filename: str
    csv_filename: str
    chunks: int
    message: str
