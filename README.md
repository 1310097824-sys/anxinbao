# 安心保 · AI 智能保险顾问平台

一个把「咨询 → 选品 → 保费试算 → 投保 → 理赔」链路搬到线上的保险优选平台。用户用自然语言描述需求，系统借助大模型与 RAG 检索给出可回溯到条款原文的产品方案；客服对话由**单工具意图分发的 Agent** 驱动。

---

## 目录

- [技术栈](#技术栈)
- [系统架构](#系统架构)
- [核心功能](#核心功能)
- [项目结构](#项目结构)
- [快速开始](#快速开始)
- [API 接口](#api-接口)
- [数据库](#数据库)
- [部署](#部署)
- [自测](#自测)

---

## 技术栈

| 层 | 技术 |
|---|---|
| 前端 | React 18 + TypeScript + Vite 6 + Ant Design 5 |
| 后端 | Python 3.14 + FastAPI |
| Agent 编排 | LangChain 1.x + LangGraph（`create_agent`） |
| 大模型 | DeepSeek（对话 / 意图识别），Qwen（Embedding），DashScope |
| RAG | Milvus 向量库 + MinerU 条款解析 + PostgreSQL 持久化 |
| 数据库 | PostgreSQL（业务数据 + LangGraph Checkpointer 会话记忆） |
| 部署 | Docker Compose（Postgres / etcd / MinIO / Milvus / Attu） |

---

## 系统架构

```
用户 ──> React 前端 ──SSE──> FastAPI(/api/v1/chat)
                                   │
                                   ▼
                     ┌─────────────────────────────┐
                     │  单工具意图分发 Agent        │
                     │  insurance_customer_service  │
                     │  intent: 1 / 2 / 3           │
                     └──────────────┬──────────────┘
                                    │  if 分支
              ┌─────────────────────┼─────────────────────┐
              ▼                     ▼                     ▼
        intent=1               intent=2               intent=3
        固定拒答文案            产品列表查询            预算筛选产品
        （不访问数据库）        ProductService.list_product  ProductService.list_candidates
                                    │
                                    ▼
                          PostgreSQL(products) + Checkpointer(会话记忆)
```

Agent 只注册 **1 个统一工具**，大模型通过填写工具中固定的 `intent` 枚举参数完成意图识别，工具内部再按 `intent` 分支调用 `ProductService` 的不同查询方法。详见 [`agent-service/app/agents/`](agent-service/app/agents/) 与交付文档 [`功能说明.md`](功能说明.md)。

---

## 核心功能

### 1. 单工具意图分发的保险客服 Agent

| intent | 场景 | 行为 |
|---|---|---|
| `1` | 与保险无关的问题（闲聊、讲故事等） | 直接返回固定拒答文案，**不访问数据库** |
| `2` | 查看 / 列出保险产品 | 调用 `ProductService.list_product()` |
| `3` | 给定预算筛选 / 推荐产品 | 提取 `category` + `budget`，调用 `ProductService.list_candidates()` |

提示词让模型先识别意图、再提取业务参数（`category`、`budget`），最后调用工具并组织回复。

### 2. RAG 条款检索

保险条款经 MinerU 解析后切片入库，Embedding 写入 Milvus；检索器按产品 ID 召回条款片段，供 Agent 引用原文作答。

### 3. 保险业务域

产品中心（含险种 / 保费区间 / 亮点）、保费试算、保单、理赔、方案管理等结构化业务能力，数据落在 PostgreSQL（详见「数据库」）。

### 4. 会话管理

基于 LangGraph `AsyncPostgresSaver` 持久化多轮对话，前端以 `thread_id` 区分会话，支持会话列表、历史消息与删除。

---

## 项目结构

```
anxinbao/
├── agent-service/                 # Python 后端 + Agent 服务
│   ├── app/
│   │   ├── agents/                # Agent 核心（单工具意图分发）
│   │   │   ├── tools.py           # 唯一工具：insurance_customer_service
│   │   │   ├── insurance_advisor.py  # Agent 构建 + 提示词
│   │   │   └── orchestrator.py    # 编排入口 init_insurance_agent()
│   │   ├── modules/               # 业务模块
│   │   │   ├── product/           # 产品中心（model/repository/service/router）
│   │   │   ├── chat/              # SSE 对话接口
│   │   │   └── chat_thread/       # 会话管理
│   │   ├── rag/                   # RAG 检索管线
│   │   ├── infra/                 # 数据库 / Checkpointer
│   │   ├── core/                  # 配置 / 日志 / 异常
│   │   └── main.py                # FastAPI 入口
│   ├── data/                      # 条款 PDF、费率表等原始资料
│   ├── notebooks/                 # 实验与数据处理 Notebook
│   ├── scripts/                   # 数据导入脚本
│   ├── pyproject.toml             # 依赖声明
│   └── uv.lock                    # 依赖锁文件
├── frontend/                      # React + TypeScript 前端
│   └── src/
│       ├── AdvisorPage.tsx        # 智能顾问对话页
│       ├── HomePage.tsx / ApplicationPage.tsx
│       ├── api.ts / types.ts      # 接口与类型
│       └── ...
├── deploy/                        # Docker Compose 与数据库初始化
│   ├── docker-compose.yml
│   └── postgres/init/*.sql
├── 功能说明.md                    # 单工具 Agent 交付文档（含代码块）
└── README.md
```

---

## 快速开始

### 前置条件

- Python 3.14+、[uv](https://docs.astral.sh/uv/)（或 pip）
- Node.js 18+、npm
- Docker + Docker Compose（用于 Postgres / Milvus 等）

### 1. 启动基础设施

```bash
cd deploy
docker compose up -d
```

包含 PostgreSQL、etcd、MinIO、Milvus、Attu。首次启动会自动执行 `postgres/init/` 下的建表脚本。

### 2. 配置后端环境变量

从模板复制并填写（`.env` 含配置值，已加入 `.gitignore` 不会入库）：

```bash
cd agent-service
cp .env.example .env
```

需要填写的项（模板中 Key 默认为空）：

```dotenv
APP_NAME=安心保
DEEPSEEK_API_KEY=<你的 DeepSeek Key>
CHAT_MODEL=deepseek-v4-flash
DASHSCOPE_API_KEY=<你的 DashScope Key>
DASHSCOPE_BASE_URL=<DashScope Base URL>
MINERU_TOKEN=<你的 MinerU Token>
DB_HOST=127.0.0.1
DB_PORT=5432
DB_NAME=insurance
DB_USER=insurance
DB_PASSWORD=insurance123
```

### 3. 安装依赖并启动后端

```bash
cd agent-service
uv sync                 # 或：pip install -e .
python -m app.main      # 默认 http://127.0.0.1:8001
```

### 4. 启动前端

```bash
cd frontend
npm install
npm run dev             # 默认 http://localhost:5173
```

前端开发态默认把 API 代理到 `http://127.0.0.1:8001`，可用 `.env.example` 中的 `VITE_BACKEND_HOST` / `VITE_BACKEND_PORT` 覆盖。

### 5. 体验三条对话

在顾问页依次输入：

1. `给我讲个故事？` → intent=1，固定拒答
2. `请列出你们平台所有的保险产品` → intent=2，产品列表
3. `我今年35岁，预算两万元，想买人寿保险，请推荐合适的产品` → intent=3，预算筛选推荐

---

## API 接口

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/health` | 健康检查 |
| `POST` | `/api/v1/chat` | SSE 流式对话（需 `x-user-id` 请求头） |
| `POST` | `/api/v1/chat-threads` | 创建会话 |
| `GET` | `/api/v1/chat-threads` | 会话列表 |
| `DELETE` | `/api/v1/chat-threads/{thread_id}` | 删除会话 |
| `GET` | `/api/v1/chat-threads/{thread_id}/messages` | 会话历史消息 |
| `GET` | `/api/v1/products` | 产品列表（可按 `category` 过滤） |
| `GET` | `/api/v1/products/candidates` | 候选产品筛选（`categories` + `premium_min`） |

---

## 数据库

`deploy/postgres/init/` 下的建表脚本定义了业务与 Agent 所需的全部表，主要包括：

- **业务域**：`products`、`rate_table_files`、`rate_plans`、`rate_table_items`、`premium_quotes`、`orders`、`claims`、`insurance_plans`、`policies`、`users` 等
- **Agent 域**：`chat_threads`（会话）、`parent_chunks`（RAG 片段）、`app_metadata` 等

会话记忆由 LangGraph `AsyncPostgresSaver` 存储在同一 PostgreSQL 实例中。

---

## 部署

`deploy/docker-compose.yml` 提供基础设施编排：

| 服务 | 端口 | 用途 |
|---|---|---|
| postgres | 5432 | 业务数据与会话记忆 |
| etcd / minio | — | Milvus 依赖 |
| milvus | 19530 | 向量检索 |
| attu | 8000 | Milvus 可视化管理 |

后端与前端分别按「快速开始」中的命令启动；生产环境可用 Nginx 托管前端静态资源并反代后端（参考 `frontend/nginx.conf`）。

---

## 自测

单工具 Agent 已通过三层验证：

- **语法**：`python -m py_compile` 全部通过
- **工具层**：三个 intent 分支正确，intent=1 确认未访问数据库
- **端到端**：真实 DeepSeek + PostgreSQL，三条界面测试用例全部通过，模型能正确提取 `category` / `budget` 参数
- **前端链路**：SSE `astream_events` 的 `messages` 事件可正常提取文本

详细结果见 [`功能说明.md`](功能说明.md)。
