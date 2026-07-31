# 技术设计文档 TDD V1.0

## 架构

- 前端：Vue3 + Element Plus
- 后端：FastAPI
- 业务数据：MySQL
- 向量检索：Qdrant
- 模型接入：OpenAI Compatible API
- 队列/缓存：Redis，Celery 预留

## 模块

- `auth` 用户与鉴权
- `kbs` 知识库
- `documents` 文档上传与解析
- `chat` 问答与会话
- `rag` 解析、分块、embedding、检索、Prompt 构造

## 当前实现边界

- 使用后台线程处理文档入库
- 使用 Qdrant 保存切片向量
- 使用 OpenAI 兼容接口完成 embeddings 与 chat completions
- 检索为“向量检索 + 简单关键词召回”合并

