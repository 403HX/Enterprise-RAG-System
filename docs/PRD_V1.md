# 企业级智能 RAG 问答系统 PRD V1.0

## 1. 文档概述

| 项目 | 内容 |
| --- | --- |
| 文档名称 | 企业级智能 RAG 问答系统产品需求文档 |
| 文档版本 | V1.0 |
| 项目类型 | 个人求职展示项目 / 企业级 RAG 实战项目 |
| 后端技术 | Python + FastAPI |
| 前端技术 | Vue3 + Element Plus |
| 业务数据库 | MySQL |
| 向量数据库 | Milvus Standalone |
| Embedding | 本地模型 `models/bge-small-zh-v1.5` |
| Chat 模型 | OpenAI 兼容 API，例如 DeepSeek |
| 部署方式 | 本地开发部署 / Docker Compose |

## 2. 产品定位

本系统是一套面向企业内部知识库问答场景的 RAG 系统。系统支持文档上传、自动解析、文本分块、本地 embedding 向量化、Milvus 向量入库、混合检索、问答生成、引用溯源、会话管理、权限管理、日志监控和系统配置。

V1.0 的目标是实现一套真实、完整、可演示、可扩展的企业级 RAG 主链路系统，便于开发者系统掌握企业级 RAG 项目的工程结构、技术选型和落地流程。

## 3. 产品目标

- 跑通从文档上传到智能问答的完整业务闭环。
- 构建具备企业项目形态的后端、前端、数据库、向量库和配置体系。
- 支持私有知识库问答与引用溯源。
- 支持本地 embedding 和远程 Chat 模型组合。
- 支持后续扩展为 reranker、Agent、多模型路由和更完整的监控系统。

## 4. 用户角色

### 普通用户

- 登录系统。
- 查看自己创建或被授权访问的知识库。
- 上传文档到有写权限的知识库。
- 针对知识库发起问答。
- 查看答案和引用片段。
- 查看和管理自己的历史会话。

### 管理员

- 管理用户。
- 管理知识库。
- 管理文档。
- 配置模型和检索参数。
- 查看日志和监控状态。
- 授权用户访问知识库。

### 运维 / 开发者

- 查看依赖服务健康状态。
- 查看文档处理状态。
- 查看检索和生成日志。
- 验证 MySQL、Milvus、模型 API 是否可用。

## 5. V1.0 功能范围

### 范围内

- 用户注册、登录、JWT 鉴权。
- 用户管理和管理员标记。
- 知识库创建、查看、修改、删除。
- 知识库用户授权。
- 文档上传、批量上传、重解析、批量重解析、删除。
- PDF、DOCX、TXT、Markdown、HTML、XLSX 基础解析。
- 文档分块和 chunk overlap。
- 本地 `bge-small-zh-v1.5` embedding。
- Milvus collection 自动创建、向量写入、删除和检索。
- 向量检索 + 简单关键词召回。
- Prompt 构造和 OpenAI 兼容 Chat API 调用。
- SSE 流式回答。
- 回答引用片段展示。
- 会话创建、重命名、清空、删除、历史查看。
- 检索日志和生成日志。
- 系统健康检查和基础指标监控。
- 系统配置，包括检索参数、分块参数、Prompt、模型配置。
- Docker Compose 管理 MySQL、Redis、Milvus、etcd、MinIO、Adminer。

### 范围外

- 多租户 SaaS。
- Agent 工具调用。
- 企业微信、飞书、钉钉集成。
- 分布式高可用部署。
- OCR 扫描件解析。
- 完整告警系统。
- 完整 reranker 精排。
- Celery 正式任务队列。

## 6. 核心业务流程

### 6.1 文档入库流程

1. 用户选择知识库并上传文档。
2. 系统校验用户是否有知识库写权限。
3. 系统保存原始文件。
4. 系统创建文档记录，状态为 `uploaded`。
5. 后台任务解析文档内容。
6. 系统按配置进行文本分块。
7. 系统调用本地 `bge-small-zh-v1.5` 生成 embedding。
8. 系统自动创建 Milvus collection。
9. 系统将向量写入 Milvus，将 chunk 元数据写入 MySQL。
10. 文档状态更新为 `done`。
11. 如果失败，文档状态更新为 `failed` 并保存失败原因。

### 6.2 问答流程

1. 用户选择知识库并输入问题。
2. 系统校验用户是否有知识库读权限。
3. 系统生成问题 embedding。
4. 系统在 Milvus 中执行向量检索。
5. 系统在 MySQL chunk 文本中执行简单关键词召回。
6. 系统合并候选片段并排序。
7. 系统拼接会话历史、检索片段和 Prompt。
8. 系统调用 OpenAI 兼容 Chat API。
9. 系统以 SSE 方式流式返回答案。
10. 系统返回引用片段。
11. 系统保存会话消息、检索日志和生成日志。

## 7. 功能需求

### 7.1 用户与鉴权

- 支持用户注册、登录和获取当前用户。
- 密码必须哈希存储。
- 业务接口必须携带 JWT。
- 管理员可查看用户列表。
- 管理员可设置用户是否为管理员。

验收标准：

- 用户可注册和登录。
- 登录后可获得 Token。
- 未登录用户无法访问业务接口。
- 管理员可管理用户状态。

### 7.2 知识库管理

- 支持知识库创建、列表、详情、修改、删除。
- 支持知识库级用户授权。
- 授权包含 `can_read` 和 `can_write`。

验收标准：

- 用户可查看自己创建或被授权的知识库。
- 用户仅可向有写权限的知识库上传文档。
- 用户仅可针对有读权限的知识库问答。

### 7.3 文档管理

- 支持单文件上传和批量上传。
- 支持文档列表、详情、切片查看。
- 支持重解析、批量重解析、删除。
- 展示处理状态、切片数量、失败原因。

支持格式：

- PDF
- DOCX
- TXT
- Markdown
- HTML
- XLSX

文档状态：

- `uploaded`
- `parsing`
- `embedding`
- `done`
- `failed`

验收标准：

- 上传后可在列表看到文档记录。
- 文档状态可变化。
- 成功后可查看切片。
- 失败后可查看失败原因。

### 7.4 文档解析与分块

- 根据文件扩展名选择解析器。
- 将文档转为纯文本。
- 使用配置项 `chunk_size` 和 `chunk_overlap` 分块。

默认参数：

- `chunk_size = 500`
- `chunk_overlap = 100`

验收标准：

- 常见文档格式可提取文本。
- 长文本可切分为多个 chunk。
- 分块结果可进入 embedding 流程。

### 7.5 向量化与向量存储

- 使用本地 `models/bge-small-zh-v1.5` 生成 embedding。
- 使用 Milvus 存储 chunk 向量。
- collection 不存在时自动创建。
- 重复处理文档时删除旧向量后重新写入。
- MySQL 保存 chunk 元数据和 `milvus_point_id`。

验收标准：

- 文档处理完成后 Milvus 中存在向量数据。
- MySQL 中存在对应 chunk 记录。
- 重解析不会产生明显脏数据。

### 7.6 检索

- 支持 Milvus 向量检索。
- 支持 MySQL 文本关键词召回。
- 支持合并去重和排序。
- 检索必须限定在当前知识库。
- 检索数量由配置项 `top_k` 控制。

默认参数：

- `top_k = 6`

验收标准：

- 用户提问后能召回相关片段。
- 返回片段仅来自当前知识库。
- 召回片段包含文档 ID、文件名、chunk 序号、内容和得分。

### 7.7 问答生成

- 基于检索片段构造 Prompt。
- 支持后台自定义系统 Prompt。
- 支持 OpenAI 兼容 Chat API。
- 支持 SSE 流式输出。
- 返回答案和引用片段。

回答规则：

- 回答必须基于检索片段。
- 依据不足时应说明“未检索到足够依据”。
- 回答应简洁、准确。

验收标准：

- 问答接口可返回文本答案。
- 前端可流式展示回答。
- 回答包含引用片段。
- 模型未配置或调用失败时返回明确错误。

### 7.8 会话管理

- 自动创建会话。
- 支持手动新建会话。
- 支持会话重命名、清空、删除。
- 保存用户消息和助手消息。
- 保存引用片段。
- 预留会话摘要字段。

验收标准：

- 每次问答后保存消息记录。
- 响应中返回 `session_id`。
- 用户可查看历史会话和消息。

### 7.9 系统配置

- 支持检索配置：`top_k`。
- 支持分块配置：`chunk_size`、`chunk_overlap`。
- 支持 Prompt 配置。
- 支持模型配置。
- 配置应持久化到 MySQL。
- 配置应实际影响 RAG 运行时行为。

验收标准：

- 修改 `top_k` 后检索数量变化。
- 修改分块参数后重解析文档时生效。
- 修改 Prompt 后问答 Prompt 生效。

### 7.10 日志与监控

- 记录检索日志。
- 记录生成日志。
- 支持日志分页查看。
- 支持系统健康检查。
- 支持基础指标监控。

监控指标：

- 知识库数量
- 文档数量
- chunk 数量
- 会话数量
- 消息数量
- 检索日志数量
- 生成日志数量
- 启用模型数量

验收标准：

- 每次问答后可查看检索和生成日志。
- `/api/health` 可返回 MySQL 和 Milvus 状态。
- 前端可查看监控概览。

## 8. 非功能需求

### 8.1 性能

- 文档上传接口秒级响应。
- 文档解析和向量化后台执行。
- 小型文本问答应在合理时间内返回。

### 8.2 稳定性

- 单个文档处理失败不影响其他文档。
- 模型调用失败应返回明确错误。
- Milvus 不可用时健康检查应显示降级。

### 8.3 安全

- 业务接口必须鉴权。
- 密码必须哈希存储。
- API Key 通过环境变量配置。
- 上传文件保存到受控目录。
- 知识库读写权限必须校验。

### 8.4 可扩展

- 后续可接入 reranker。
- 后续可升级 Celery + Redis 正式异步任务。
- 后续可扩展多模型路由。
- 后续可扩展 OCR 和复杂文档解析。

## 9. 技术架构

```text
Vue3 前端
  -> FastAPI API
    -> MySQL: 用户、知识库、文档、chunk 元数据、会话、日志、配置
    -> Milvus: chunk 向量
    -> Redis: 缓存和未来任务队列
    -> 本地 bge-small-zh-v1.5: embedding
    -> OpenAI 兼容 Chat API: 答案生成
```

## 10. 核心接口范围

### 用户

- `POST /api/auth/register`
- `POST /api/auth/login`
- `GET /api/auth/me`
- `GET /api/users`
- `PUT /api/users/{user_id}/admin`

### 知识库

- `GET /api/kbs`
- `POST /api/kbs`
- `GET /api/kbs/{kb_id}`
- `PUT /api/kbs/{kb_id}`
- `DELETE /api/kbs/{kb_id}`
- `GET /api/kbs/{kb_id}/permissions`
- `POST /api/kbs/{kb_id}/permissions`
- `DELETE /api/kbs/{kb_id}/permissions/{permission_id}`

### 文档

- `GET /api/documents`
- `GET /api/documents/{document_id}`
- `GET /api/documents/{document_id}/chunks`
- `POST /api/documents/upload`
- `POST /api/documents/upload/batch`
- `POST /api/documents/{document_id}/reparse`
- `POST /api/documents/reparse/batch`
- `DELETE /api/documents/{document_id}`

### 问答和会话

- `POST /api/chat/ask`
- `POST /api/chat/ask/stream`
- `POST /api/chat/sessions`
- `GET /api/chat/sessions`
- `GET /api/chat/sessions/{session_id}/messages`
- `PUT /api/chat/sessions/{session_id}`
- `POST /api/chat/sessions/{session_id}/clear`
- `DELETE /api/chat/sessions/{session_id}`

### 配置

- `GET /api/settings`
- `PUT /api/settings/retrieval`
- `PUT /api/settings/prompt`
- `GET /api/settings/models`
- `POST /api/settings/models`
- `PUT /api/settings/models/{model_id}`

### 日志与监控

- `GET /api/logs/retrievals`
- `GET /api/logs/generations`
- `GET /api/health`
- `GET /api/health/metrics`

## 11. 页面范围

- 登录页
- 问答页
- 知识库管理页
- 文档管理页
- 日志页
- 监控页
- 配置页
- 用户管理页

## 12. V1.0 验收标准

1. Docker Compose 可启动 MySQL、Redis、Milvus、etcd、MinIO。
2. 数据库迁移可执行成功。
3. 管理员可初始化。
4. 用户可注册和登录。
5. 用户可创建知识库。
6. 管理员或知识库拥有者可授权用户访问知识库。
7. 用户可上传文档。
8. 文档可解析、分块、本地 embedding、写入 Milvus。
9. 用户可针对知识库提问。
10. 系统可返回答案和引用片段。
11. 会话消息可保存和查看。
12. 检索和生成日志可查看。
13. 系统监控页可查看 MySQL 和 Milvus 状态。
14. 后台配置项可保存并影响运行时行为。

## 13. 后续迭代方向

- Celery + Redis 正式异步任务队列。
- Reranker 精排。
- Query rewrite。
- OCR 扫描文档解析。
- 更完整的权限体系。
- 模型调用熔断和多模型降级。
- Prometheus 指标暴露。
- Docker 化前后端服务。

