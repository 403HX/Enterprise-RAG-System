# Enterprise RAG System

基于 `FastAPI + Vue3 + MySQL + Milvus + Redis + 本地 Embedding + 本地 Reranker + OpenAI 兼容 Chat API` 的企业级 RAG 问答系统。

## 当前环境约定

- 项目现在只保留一个有效虚拟环境：`backend/.venv`
- 不要依赖裸命令 `python`、`pip`、`uvicorn`
- 不要依赖 PowerShell 提示符里是否显示 `(.venv)`
- 后端统一使用 `backend/.venv/Scripts/python.exe -m ...`

这样做的原因是：

- 你机器上可能同时存在全局 Python 和多个历史虚拟环境
- PowerShell 即使显示 `(.venv)`，也不代表实际执行的一定是项目后端环境
- 显式调用 `backend/.venv` 最稳定

## 项目目录

- 后端：`backend`
- 前端：`frontend`
- Embedding 模型：`models/bge-small-zh-v1.5`
- Reranker 模型：`modle_rerank/rerank`

## Docker 基础依赖

使用 Docker Compose 启动：

- `mysql`
- `redis`
- `etcd`
- `minio`
- `milvus`

启动命令：

```powershell
cd E:\Agent_xiangmu\ai-agents-from-zero
docker compose up -d
docker compose ps
```

## 环境变量

第一次使用时，确认这两个配置文件存在：

```powershell
copy .env.example .env
copy backend\.env.example backend\.env
```

说明：

- 根目录 `.env` 给 Docker Compose 用
- `backend/.env` 给 FastAPI 用

## 后端标准启动方式

### 1. 初始化后端环境

推荐脚本：

```powershell
cd E:\Agent_xiangmu\ai-agents-from-zero
powershell -ExecutionPolicy Bypass -File .\backend\scripts\bootstrap_backend.ps1
```

等价手工命令：

```powershell
cd E:\Agent_xiangmu\ai-agents-from-zero\backend
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m app.scripts.init_admin
```

### 2. 启动后端开发服务

推荐脚本：

```powershell
cd E:\Agent_xiangmu\ai-agents-from-zero
powershell -ExecutionPolicy Bypass -File .\backend\scripts\start_backend.ps1
```

等价手工命令：

```powershell
cd E:\Agent_xiangmu\ai-agents-from-zero\backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

### 3. 启动 Celery Worker

当你希望文档上传、重解析真正走 `Celery + Redis` 队列时，再额外启动一个 worker 终端。

推荐脚本：

```powershell
cd E:\Agent_xiangmu\ai-agents-from-zero
powershell -ExecutionPolicy Bypass -File .\backend\scripts\start_worker.ps1
```

等价手工命令：

```powershell
cd E:\Agent_xiangmu\ai-agents-from-zero\backend
.\.venv\Scripts\python.exe -m celery -A app.workers.celery_app:celery_app worker --pool solo --loglevel info
```

如果不启动 worker：

- 问答检索缓存仍然可用
- 文档上传会自动回退到原来的 `BackgroundTasks`
- 不会影响主链路可用性

### 4. 管理员账号

读取 `backend/.env` 中的初始化配置：

```env
INIT_ADMIN_USERNAME=admin
INIT_ADMIN_EMAIL=admin@example.com
INIT_ADMIN_PASSWORD=ChangeMe123!
```

## 前端标准启动方式

```powershell
cd E:\Agent_xiangmu\ai-agents-from-zero\frontend
npm config set registry https://registry.npmmirror.com
npm config delete proxy
npm config delete https-proxy
npm config delete http-proxy
npm install
npm run dev
```

如果 npm 报 `127.0.0.1:7890` 之类的错误，通常说明本机残留了代理配置。

## backend/.env 关键配置

至少确认这些配置正确：

```env
MYSQL_HOST=127.0.0.1
MYSQL_PORT=3307
MYSQL_DB=rag_system
MYSQL_USER=rag_user
MYSQL_PASSWORD=rag_pass

MILVUS_HOST=127.0.0.1
MILVUS_PORT=19530
MILVUS_COLLECTION=rag_chunks

OPENAI_API_KEY=your-chat-api-key
OPENAI_BASE_URL=https://api.deepseek.com/v1
CHAT_MODEL=deepseek-chat

EMBEDDING_MODEL=bge-small-zh-v1.5
PREFER_LOCAL_EMBEDDING=true
LOCAL_EMBEDDING_MODEL_DIR=../models/bge-small-zh-v1.5

ENABLE_RERANKER=true
LOCAL_RERANK_MODEL_DIR=../modle_rerank/rerank
RERANK_CANDIDATE_COUNT=12
```

## 首次验证流程

1. 启动 Docker 基础服务
2. 启动后端
3. 启动前端
4. 使用管理员登录
5. 创建知识库
6. 上传测试文档
7. 等待文档处理完成
8. 在问答页提问
9. 检查回答、引用、会话历史、上下文连续追问

## 已确认的启动原则

- 后端不要再使用裸命令 `python`
- 后端不要再使用裸命令 `pip`
- 后端不要再使用裸命令 `uvicorn`
- 后端统一使用 `backend/.venv/Scripts/python.exe -m ...`
- 当前项目根目录旧 `.venv` 已删除，避免解释器混乱
