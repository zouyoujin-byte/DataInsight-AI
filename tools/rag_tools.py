# tools/rag_tools.py — RAG 知识检索工具

from langchain_community.embeddings import DashScopeEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pathlib import Path
from typing import Optional

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import (
    LLM_API_KEY, EMBEDDING_MODEL,
    KNOWLEDGE_DIR, VECTORSTORE_DIR,
    CHUNK_SIZE, CHUNK_OVERLAP, RAG_TOP_K,
)


def get_embeddings() -> DashScopeEmbeddings:
    """获取 Embedding 模型实例（DashScope）"""
    return DashScopeEmbeddings(
        model=EMBEDDING_MODEL,
        dashscope_api_key=LLM_API_KEY,
    )


def load_document(filepath: Path) -> str:
    """
    加载文档内容，支持 .txt / .md / .pdf

    Args:
        filepath: 文档路径

    Returns:
        文档文本内容
    """
    suffix = filepath.suffix.lower()

    if suffix in (".txt", ".md"):
        for encoding in ["utf-8", "gbk", "gb2312", "latin1"]:
            try:
                return filepath.read_text(encoding=encoding)
            except UnicodeDecodeError:
                continue
        raise ValueError(f"无法解码文件: {filepath.name}")

    elif suffix == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError:
            raise ImportError("需要安装 pypdf: pip install pypdf")
        reader = PdfReader(str(filepath))
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n\n".join(pages)

    else:
        raise ValueError(f"不支持的文件格式: {suffix}，支持 .txt / .md / .pdf")


def chunk_document(text: str) -> list[str]:
    """
    将文档切分为小片段

    使用 RecursiveCharacterTextSplitter：
    - 优先按段落、句子、逗号切分，保持语义完整
    - chunk_size 控制每片最大字符数
    - chunk_overlap 让相邻片段有重叠，避免信息丢失
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", "。", "；", "，", " ", ""],
    )
    return splitter.split_text(text)


def _get_vectorstore_path(csv_filename: str) -> Path:
    """获取某个 CSV 关联的向量库存储路径"""
    name = Path(csv_filename).stem
    return VECTORSTORE_DIR / name


def build_knowledge_base(csv_filename: str, doc_filepath: Path) -> dict:
    """
    为某个 CSV 文件构建/追加知识库

    流程：加载文档 → 切片 → 向量化 → 存入 FAISS

    Args:
        csv_filename: 关联的 CSV 文件名（用于隔离不同数据集的知识库）
        doc_filepath: 知识文档路径

    Returns:
        {"success": bool, "chunks": int, "error": str|None}
    """
    try:
        text = load_document(doc_filepath)
        if not text.strip():
            return {"success": False, "chunks": 0, "error": "文档内容为空"}

        chunks = chunk_document(text)
        if not chunks:
            return {"success": False, "chunks": 0, "error": "文档切片为空"}

        embeddings = get_embeddings()
        store_path = _get_vectorstore_path(csv_filename)
        store_path.mkdir(parents=True, exist_ok=True)

        # 如果已有向量库，加载后追加；否则新建
        if (store_path / "index.faiss").exists():
            vectorstore = FAISS.load_local(
                str(store_path), embeddings,
                allow_dangerous_deserialization=True,
            )
            new_store = FAISS.from_texts(chunks, embeddings)
            vectorstore.merge_from(new_store)
        else:
            vectorstore = FAISS.from_texts(chunks, embeddings)

        vectorstore.save_local(str(store_path))

        return {"success": True, "chunks": len(chunks), "error": None}

    except Exception as e:
        return {"success": False, "chunks": 0, "error": str(e)}


def query_knowledge(csv_filename: str, query: str, top_k: int = RAG_TOP_K) -> str:
    """
    检索与查询最相关的知识片段

    Args:
        csv_filename: 关联的 CSV 文件名
        query: 用户问题
        top_k: 返回最相关的 k 个片段

    Returns:
        拼接后的知识上下文文本，无知识库时返回空字符串
    """
    store_path = _get_vectorstore_path(csv_filename)

    if not (store_path / "index.faiss").exists():
        return ""

    try:
        embeddings = get_embeddings()
        vectorstore = FAISS.load_local(
            str(store_path), embeddings,
            allow_dangerous_deserialization=True,
        )

        docs = vectorstore.similarity_search(query, k=top_k)

        if not docs:
            return ""

        context_parts = []
        for i, doc in enumerate(docs, 1):
            context_parts.append(f"[知识片段{i}] {doc.page_content}")

        return "\n\n".join(context_parts)

    except Exception:
        return ""


def has_knowledge_base(csv_filename: str) -> bool:
    """检查某个 CSV 是否有关联的知识库"""
    store_path = _get_vectorstore_path(csv_filename)
    return (store_path / "index.faiss").exists()


def delete_knowledge_base(csv_filename: str) -> bool:
    """删除某个 CSV 关联的知识库"""
    import shutil
    store_path = _get_vectorstore_path(csv_filename)
    if store_path.exists():
        shutil.rmtree(store_path)
        return True
    return False
