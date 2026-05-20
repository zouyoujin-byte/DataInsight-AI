# data_tools.py — 数据处理工具（供 Agent 调用）

import pandas as pd
import json
from pathlib import Path

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import UPLOAD_DIR


def load_csv(filename: str) -> pd.DataFrame:
    """加载 CSV 文件为 DataFrame"""
    filepath = UPLOAD_DIR / filename
    if not filepath.exists():
        raise FileNotFoundError(f"文件不存在: {filename}")
    # 尝试常见编码
    for encoding in ["utf-8", "gbk", "gb2312", "latin1"]:
        try:
            return pd.read_csv(filepath, encoding=encoding)
        except UnicodeDecodeError:
            continue
    raise ValueError(f"无法解码文件: {filename}")


def get_data_summary(df: pd.DataFrame) -> str:
    """
    获取 DataFrame 的摘要信息（传给 LLM 用）
    返回 JSON 格式的字符串，包含：
    - 列名和类型
    - 前5行数据
    - 基本统计
    - 缺失值信息
    """
    summary = {
        "shape": {"rows": len(df), "columns": len(df.columns)},
        "columns": [],
        "head": json.loads(df.head(5).to_json(orient="records", force_ascii=False)),
        "null_counts": json.loads(df.isnull().sum().to_json()),
    }

    for col in df.columns:
        col_info = {
            "name": col,
            "dtype": str(df[col].dtype),
            "unique": int(df[col].nunique()),
        }
        # 数值列加统计
        if pd.api.types.is_numeric_dtype(df[col]):
            col_info["min"] = float(df[col].min()) if not pd.isna(df[col].min()) else None
            col_info["max"] = float(df[col].max()) if not pd.isna(df[col].max()) else None
            col_info["mean"] = round(float(df[col].mean()), 2) if not pd.isna(df[col].mean()) else None
        summary["columns"].append(col_info)

    return json.dumps(summary, ensure_ascii=False, indent=2)


def get_column_samples(df: pd.DataFrame, column: str, n: int = 10) -> str:
    """获取某列的唯一值样本"""
    if column not in df.columns:
        return f"列 '{column}' 不存在，可用列: {list(df.columns)}"
    samples = df[column].dropna().unique()[:n].tolist()
    return json.dumps(samples, ensure_ascii=False)


def format_chat_history(chat_history: list) -> str:
    """
    将对话历史格式化为 LLM 可读的文本
    
    Args:
        chat_history: [{"role": "user/assistant", "content": "..."}]
    
    Returns:
        格式化的对话历史文本，空历史返回空字符串
    """
    if not chat_history:
        return ""
    lines = []
    for msg in chat_history:
        role = "用户" if msg.get("role") == "user" else "助手"
        content = msg.get("content", "")[:300]  # 截断防止超长
        lines.append(f"{role}: {content}")
    return "对话历史：\n" + "\n".join(lines)
