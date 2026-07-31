# 安装与运行手册

## 1. 必装软件

- Python 3.11
- Node.js 20 LTS
- Docker Desktop
- Git

## 2. 模型 API

本项目使用 OpenAI 兼容 API，需要准备：

- `OPENAI_API_KEY`
- `OPENAI_BASE_URL`
- `CHAT_MODEL`
- `EMBEDDING_MODEL`

兼容供应商包括：

- OpenAI
- OpenRouter
- 阿里百炼兼容网关
- DeepSeek 兼容网关
- 任何支持 OpenAI 风格 `/chat/completions` 和 `/embeddings` 的服务

## 3. 后端启动

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload
```

## 4. 前端启动

```bash
cd frontend
npm install
npm run dev
```

## 5. 依赖服务

```bash
docker compose up -d
```

依赖端口：

- MySQL: `3306`
- Redis: `6379`
- Qdrant: `6333`
- Adminer: `8080`

