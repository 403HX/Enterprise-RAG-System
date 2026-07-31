# V1.0 接口与页面使用说明

## 文档用途

本文件用于：

- 自己按顺序启动、使用、演示项目
- 了解每个页面的作用和操作方式
- 了解每组接口的职责和调用场景
- 做项目联调、自测、演示彩排

这不是 PRD，也不是技术设计文档，而是“项目怎么用”的操作手册。

## 一、系统定位

当前项目是一个企业级 RAG V1.0 系统，核心目标是把企业文档变成可检索、可问答、可追踪、可管理的知识服务。

当前已经具备的核心能力：

- 用户登录与角色控制
- 知识库管理与授权
- 文档上传、解析、分块、向量化、入库
- 混合检索、Reranker 重排、问答生成
- 多轮会话与摘要压缩
- 检索缓存、问答缓存
- Celery 文档任务分发
- 限流、日志、监控

## 二、启动前准备

### 1. 基础依赖

- 后端虚拟环境：`backend/.venv`
- MySQL
- Milvus
- Redis
- MinIO
- etcd
- Node.js

### 2. 模型与配置

- 本地 embedding 模型目录：`models/bge-small-zh-v1.5`
- 本地 reranker 模型目录：`modle_rerank/rerank`
- Chat 模型通过 `backend/.env` 配置 OpenAI 兼容接口

### 3. 启动命令

后端：

```powershell
cd E:\Agent_xiangmu\ai-agents-from-zero\backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Celery worker：

```powershell
cd E:\Agent_xiangmu\ai-agents-from-zero
powershell -ExecutionPolicy Bypass -File .\backend\scripts\start_worker.ps1
```

前端：

```powershell
cd E:\Agent_xiangmu\ai-agents-from-zero\frontend
npm run dev
```

数据库迁移：

```powershell
cd E:\Agent_xiangmu\ai-agents-from-zero\backend
.\.venv\Scripts\python.exe -m alembic upgrade head
```

## 三、角色说明

### 1. 管理员

功能用途：

- 管理用户
- 管理知识库
- 管理知识库授权
- 配置模型与系统参数
- 查看全部日志与监控

### 2. 普通用户

功能用途：

- 访问已授权知识库
- 上传有写权限的知识库文档
- 在有读权限的知识库中问答
- 查看自己的会话和自己的日志

## 四、页面级使用说明

## 1. 登录页

页面用途：

- 输入用户名和密码
- 获取登录 token
- 进入系统

你需要关注的功能：

- 登录成功后 token 会写入浏览器本地存储
- 登录失效后前端会自动跳回登录页
- 如果接口返回 `429`，页面会提示“请求过于频繁”

对应接口：

- `POST /api/auth/login`
- `GET /api/auth/me`

## 2. 问答页

页面用途：

- 选择知识库并提问
- 展示流式回答
- 展示引用片段
- 展示缓存命中状态
- 管理会话历史

你需要关注的功能：

- 支持流式输出
- 支持引用文档片段
- 支持连续追问
- 支持显示“检索缓存命中”
- 支持显示“回答来自缓存”或“回答实时生成”

常见使用流程：

1. 选择知识库
2. 创建或进入一个会话
3. 提问
4. 查看回答和引用
5. 连续追问验证上下文

对应接口：

- `POST /api/chat/ask`
- `POST /api/chat/ask/stream`
- `POST /api/chat/sessions`
- `GET /api/chat/sessions`
- `GET /api/chat/sessions/{session_id}/messages`
- `PUT /api/chat/sessions/{session_id}`
- `POST /api/chat/sessions/{session_id}/clear`
- `DELETE /api/chat/sessions/{session_id}`

功能注释：

- `/api/chat/ask`
  用于同步问答，适合测试接口和非流式场景
- `/api/chat/ask/stream`
  用于流式问答，适合真实聊天体验
- `/api/chat/sessions`
  用于会话创建与历史管理

## 3. 知识库页

页面用途：

- 创建知识库
- 修改知识库基础信息
- 分配知识库读写权限

你需要关注的功能：

- 知识库是文档和问答的业务容器
- 用户是否能看到文档、是否能问答，取决于这里的授权

对应接口：

- `GET /api/kbs`
- `POST /api/kbs`
- `GET /api/kbs/{kb_id}`
- `PUT /api/kbs/{kb_id}`
- `DELETE /api/kbs/{kb_id}`
- `GET /api/kbs/{kb_id}/permissions`
- `POST /api/kbs/{kb_id}/permissions`
- `DELETE /api/kbs/{kb_id}/permissions/{permission_id}`

功能注释：

- `/permissions`
  用于给用户分配 `can_read` / `can_write`
- `DELETE /api/kbs/{kb_id}`
  用于删除知识库，通常要先确认文档与业务影响

## 4. 文档管理页

页面用途：

- 批量上传文档
- 查看文档状态
- 重解析文档
- 删除文档
- 查看文档分块
- 查看任务来源和重试次数

你需要关注的功能：

- 文档状态包括：
  - `queued`
  - `parsing`
  - `embedding`
  - `done`
  - `failed`
- 任务来源包括：
  - `celery`
  - `background`
- 重解析会增加 `retry_count`
- 页面会自动轮询刷新处理中任务

对应接口：

- `GET /api/documents`
- `GET /api/documents/{document_id}`
- `GET /api/documents/{document_id}/chunks`
- `POST /api/documents/upload`
- `POST /api/documents/upload/batch`
- `POST /api/documents/{document_id}/reparse`
- `POST /api/documents/reparse/batch`
- `DELETE /api/documents/{document_id}`

功能注释：

- `/upload`
  单文件上传
- `/upload/batch`
  多文件批量上传
- `/reparse`
  手动重跑文档处理链路
- `/chunks`
  查看当前文档被切成了哪些分块，适合排查召回质量

## 5. 设置页

页面用途：

- 配置检索参数
- 配置缓存参数
- 配置限流参数
- 配置摘要压缩参数
- 配置模型列表

你需要关注的功能：

- `top_k`
  控制最终送给模型的片段数量
- `chunk_size`
  控制文档分块长度
- `use_reranker`
  控制是否启用重排
- `use_retrieval_cache`
  控制是否启用检索缓存
- `use_answer_cache`
  控制是否启用问答缓存
- `use_rate_limit`
  控制是否启用限流
- `summary_trigger_messages`
  控制会话压缩阈值

对应接口：

- `GET /api/settings`
- `PUT /api/settings/retrieval`
- `PUT /api/settings/prompt`
- `GET /api/settings/models`
- `POST /api/settings/models`
- `PUT /api/settings/models/{model_id}`
- `DELETE /api/settings/models/{model_id}`

功能注释：

- `/settings/retrieval`
  不只是“检索参数”，这里也承载缓存和限流配置
- `/settings/prompt`
  用于控制系统 Prompt 和摘要策略
- `/settings/models`
  用于维护 chat / embedding 模型配置

## 6. 日志页

页面用途：

- 查看检索日志
- 查看生成日志
- 区分正常请求、缓存命中、限流拒绝、失败请求

你需要关注的功能：

- 检索日志可看：
  - 问题内容
  - 向量命中数
  - 关键词命中数
  - 最终片段数
  - 缓存命中
  - 状态
- 生成日志可看：
  - 问题内容
  - 模型名
  - 缓存命中
  - 状态
  - 错误信息

对应接口：

- `GET /api/logs/retrievals`
- `GET /api/logs/generations`

功能注释：

- `status=success`
  正常成功
- `status=failed`
  模型或流程失败
- `status=rate_limited`
  被系统限流拒绝

## 7. 监控页

页面用途：

- 查看依赖健康状态
- 查看系统核心指标
- 查看缓存与限流命中情况
- 查看文档任务处理情况

你需要关注的功能：

- 健康依赖：
  - MySQL
  - Milvus
  - Redis
- 核心指标：
  - 文档数量
  - 处理中/失败文档数
  - 文档重试总数
  - 日志数量
  - 缓存命中数
  - 限流命中数

对应接口：

- `GET /api/health`
- `GET /api/health/metrics`

功能注释：

- `/health`
  用于看依赖是否活着
- `/health/metrics`
  用于看业务侧指标是否正常变化

## 8. 用户页

页面用途：

- 管理员查看用户列表
- 管理员修改用户管理员状态

对应接口：

- `GET /api/users`
- `PUT /api/users/{user_id}`

功能注释：

- 这里只做基础用户管理，不做复杂组织架构

## 五、接口分组说明

### 1. 认证接口组

用途：

- 登录
- 注册
- 获取当前用户

接口：

- `POST /api/auth/register`
- `POST /api/auth/login`
- `GET /api/auth/me`

### 2. 知识库接口组

用途：

- 知识库管理
- 知识库授权

### 3. 文档接口组

用途：

- 文档上传
- 文档处理
- 文档重试
- 文档分块查看

### 4. 问答接口组

用途：

- 问答
- 会话
- 消息历史

### 5. 设置接口组

用途：

- 系统参数配置
- 模型配置

### 6. 日志与监控接口组

用途：

- 追踪请求行为
- 观察系统运行状态

## 六、标准演示流程

### 场景一：完整 RAG 主链路演示

1. 管理员登录
2. 创建知识库
3. 上传一个制度类文档
4. 等文档状态到 `done`
5. 进入问答页提问
6. 查看回答和引用
7. 连续追问
8. 查看日志页和监控页

### 场景二：缓存演示

1. 连续问两次同一个问题
2. 第二次观察问答页缓存标记
3. 打开监控页看缓存命中数增加
4. 打开日志页看 `cache_hit`

### 场景三：限流演示

1. 在设置页把问答限流次数调小
2. 连续快速提问
3. 观察前端 `429` 提示
4. 打开日志页确认状态为 `限流拒绝`
5. 打开监控页确认限流命中数增加

### 场景四：文档任务演示

1. 上传文档
2. 查看状态从 `queued` 到 `done`
3. 查看任务来源是 `celery` 还是 `background`
4. 触发重解析
5. 查看 `retry_count` 增加

## 七、常见问题

### 1. 为什么同一时间不同问题也会被限流

因为当前限流是按“用户 + 时间窗口 + 请求次数”计算，不看问题内容。

### 2. 为什么日志里会出现 `rate_limited`

说明请求已经进到系统，但在业务执行前被限流拒绝了。

### 3. 为什么文档任务来源有时是 `background`

说明 Celery 投递失败或未启用，系统自动降级到 FastAPI 后台任务。

### 4. 为什么监控页里缓存命中为 0

说明你当前提问命中缓存条件较少，或者 Redis 不可用，或者配置里关闭了缓存。

## 八、你应该怎么用这份文档

建议顺序：

1. 先按“启动前准备”把系统跑起来
2. 再按“页面级使用说明”逐页熟悉
3. 再按“标准演示流程”完整走 2 到 3 遍
4. 演示完成后再结合 `project.md` 看技术实现
