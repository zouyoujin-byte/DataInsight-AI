# DataInsight AI — 多 Agent 数据分析系统

基于 LangGraph 的多 Agent 数据分析系统，支持上传 CSV、智能分析、可视化、生成报告。

## 架构

```
用户上传CSV → 调度Agent → 分配给专业Agent协作 → 生成报告

  ┌──────────┐
  │ 调度Agent │ ← 理解需求，分配任务
  └────┬─────┘
       │
       ├──→ ┌────────────┐
       │    │ 数据分析Agent │ ← 清洗数据 + 统计分析
       │    └─────┬──────┘
       │          │
       ├──→ ┌────────────┐
       │    │ 可视化Agent  │ ← 生成图表
       │    └─────┬──────┘
       │          │
       └──→ ┌────────────┐
            │ 报告Agent   │ ← 汇总生成报告
            └────────────┘
```

## 项目结构

```
DataInsight/
├── __init__.py          # 项目说明
├── config.py            # 配置管理（LLM、路径、安全限制）
├── models.py            # Pydantic 数据模型
├── graph.py             # LangGraph 状态图（核心工作流）
├── main.py              # FastAPI 入口
├── create_sample_data.py # 生成测试数据
├── test_run.py          # 端到端测试（简单查询）
├── test_run2.py         # 端到端测试（全面分析）
├── agents/
│   ├── __init__.py
│   ├── orchestrator.py  # 调度 Agent
│   ├── analyst.py       # 数据分析 Agent（代码生成 + 自修复）
│   ├── visualizer.py    # 可视化 Agent（图表生成 + 自修复）
│   └── reporter.py      # 报告 Agent
├── tools/
│   ├── __init__.py
│   ├── safe_exec.py     # 安全代码执行沙箱
│   ├── data_tools.py    # 数据加载/摘要工具
│   └── chart_tools.py   # 图表工具
├── uploads/             # 上传的 CSV 文件
└── outputs/             # 生成的图表
```

## 快速开始

### 1. 安装依赖

```bash
pip install langchain langchain-openai langgraph pandas numpy matplotlib fastapi uvicorn python-dotenv pydantic
```

### 2. 配置 API Key

在项目根目录创建 `.env` 文件：

```
DASHSCOPE_API_KEY=your_api_key_here
```

### 3. 生成测试数据

```bash
python create_sample_data.py
```

### 4. 运行测试

```bash
# 简单查询测试
python test_run.py

# 全面分析测试
python test_run2.py
```

### 5. 启动 API 服务

```bash
python main.py
```

服务启动后访问 http://localhost:8003/docs 查看 API 文档。

## API 接口

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/upload` | POST | 上传 CSV 文件 |
| `/api/analyze` | POST | 执行数据分析 |
| `/api/analyze/stream` | POST | 流式数据分析（SSE） |
| `/api/charts/{filename}` | GET | 获取生成的图表 |
| `/api/data/{filename}/preview` | GET | 预览数据 |
| `/api/health` | GET | 健康检查 |

## 核心特性

- **多 Agent 协作**：调度 Agent 智能分配任务给专业 Agent
- **代码自修复**：分析/可视化 Agent 生成代码出错时自动修复
- **安全沙箱**：禁止导入危险模块，限制执行时间和输出长度
- **条件路由**：根据需求动态跳过不需要的步骤
- **中文支持**：图表和报告完整支持中文

## 技术栈

- **LangGraph** — 多 Agent 工作流编排
- **LangChain** — LLM 调用框架
- **FastAPI** — Web API 服务
- **Pandas/NumPy** — 数据分析
- **Matplotlib** — 数据可视化
- **通义千问** — LLM 模型
