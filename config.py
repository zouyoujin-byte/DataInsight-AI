# config.py — 配置管理

import os
from dotenv import load_dotenv
from pathlib import Path

load_dotenv()

# ─── 项目路径 ───
BASE_DIR = Path(__file__).parent
UPLOAD_DIR = BASE_DIR / "uploads"
OUTPUT_DIR = BASE_DIR / "outputs"

UPLOAD_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

# ─── LLM 配置 ───
LLM_API_KEY = os.environ.get("DASHSCOPE_API_KEY", "")
LLM_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"
LLM_MODEL = "qwen-turbo"

# ─── RAG 配置 ───
KNOWLEDGE_DIR = BASE_DIR / "knowledge"
# FAISS 不支持中文路径，向量库存储在用户临时目录下
VECTORSTORE_DIR = Path(os.environ.get("LOCALAPPDATA", os.path.expanduser("~"))) / "DataInsight" / "vectorstores"

KNOWLEDGE_DIR.mkdir(exist_ok=True)
VECTORSTORE_DIR.mkdir(parents=True, exist_ok=True)

EMBEDDING_MODEL = "text-embedding-v3"
CHUNK_SIZE = 500              # 文档切片大小（字符）
CHUNK_OVERLAP = 100           # 切片重叠（字符）
RAG_TOP_K = 3                 # 检索返回的最相关片段数

# ─── 安全执行限制 ───
MAX_EXECUTION_TIME = 30       # 代码最长执行时间（秒）
MAX_OUTPUT_LENGTH = 5000      # 单次输出最大字符数
MAX_RETRIES = 2               # Agent 代码自修复最大重试次数
FORBIDDEN_IMPORTS = [         # 禁止导入的模块
    "os", "sys", "subprocess", "shutil", "socket",
    "requests", "urllib", "http", "importlib",
    "ctypes", "multiprocessing", "threading",
]

# ─── FastAPI 配置 ───
API_HOST = "0.0.0.0"
API_PORT = 8003
