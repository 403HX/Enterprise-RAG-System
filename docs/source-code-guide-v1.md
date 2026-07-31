# 源码导读文档 V1.0

## 文档用途

本文件用于帮助你按正确顺序阅读源码，快速掌握：

- 项目从哪里启动
- 每层代码分别负责什么
- 每个关键文件应该重点看什么
- 哪些文件最值得你反复读
- Redis 在当前版本里为什么存在但没有真正承担核心业务

这份文档建议和 [`project.md`](E:/Agent_xiangmu/ai-agents-from-zero/project.md:1) 配合阅读。

---

## 一、推荐阅读顺序

如果你想最短时间掌握这个项目，不要从数据库模型或前端页面开始乱看，建议严格按下面顺序。

### 1. 先看系统入口

先看：

- [`backend/app/main.py`](E:/Agent_xiangmu/ai-agents-from-zero/backend/app/main.py:1)
- [`backend/app/api/router.py`](E:/Agent_xiangmu/ai-agents-from-zero/backend/app/api/router.py:1)

你要看懂的点：

- FastAPI 应用是怎么创建的
- 全局异常、CORS、路由是怎么挂进去的
- 后端开放了哪些业务模块

你要形成的认识：

- `main.py` 是应用入口
- `api/router.py` 是总路由分发入口

---

### 2. 再看基础设施层

重点看：

- [`backend/app/core/config.py`](E:/Agent_xiangmu/ai-agents-from-zero/backend/app/core/config.py:1)
- [`backend/app/core/db.py`](E:/Agent_xiangmu/ai-agents-from-zero/backend/app/core/db.py:1)
- [`backend/app/core/deps.py`](E:/Agent_xiangmu/ai-agents-from-zero/backend/app/core/deps.py:1)
- [`backend/app/core/security.py`](E:/Agent_xiangmu/ai-agents-from-zero/backend/app/core/security.py:1)
- [`backend/app/core/exceptions.py`](E:/Agent_xiangmu/ai-agents-from-zero/backend/app/core/exceptions.py:1)

你要看懂的点：

- `.env` 配置如何进入系统
- 数据库 session 如何注入到接口
- 当前用户如何从 token 中解析
- 管理员鉴权和普通用户鉴权怎么实现
- 接口异常为什么能统一返回结构

这里是整个项目的“地基”。

如果这一层没看懂，后面 service 看起来都会乱。

---

### 3. 再看数据库模型层

重点看：

- [`backend/app/models`](E:/Agent_xiangmu/ai-agents-from-zero/backend/app/models:1)

建议重点关注这些模型文件：

- `user`
- `knowledge_base`
- `document`
- `document_chunk`
- `chat_session`
- `chat_message`
- `system_setting`
- `retrieval_log`
- `generation_log`

你要看懂的点：

- 用户和知识库如何关联
- 文档和分块如何关联
- 会话和消息如何关联
- 设置为什么放在数据库里
- 日志为什么要单独建表

理解数据库表结构之后，你会更容易明白 service 为什么这么写。

---

### 4. 再看 API 路由层

目录：

- [`backend/app/api/routes`](E:/Agent_xiangmu/ai-agents-from-zero/backend/app/api/routes:1)

推荐顺序：

1. [`auth.py`](E:/Agent_xiangmu/ai-agents-from-zero/backend/app/api/routes/auth.py:1)
2. [`kbs.py`](E:/Agent_xiangmu/ai-agents-from-zero/backend/app/api/routes/kbs.py:1)
3. [`documents.py`](E:/Agent_xiangmu/ai-agents-from-zero/backend/app/api/routes/documents.py:1)
4. [`chat.py`](E:/Agent_xiangmu/ai-agents-from-zero/backend/app/api/routes/chat.py:1)
5. [`settings.py`](E:/Agent_xiangmu/ai-agents-from-zero/backend/app/api/routes/settings.py:1)
6. [`logs.py`](E:/Agent_xiangmu/ai-agents-from-zero/backend/app/api/routes/logs.py:1)
7. [`users.py`](E:/Agent_xiangmu/ai-agents-from-zero/backend/app/api/routes/users.py:1)
8. [`health.py`](E:/Agent_xiangmu/ai-agents-from-zero/backend/app/api/routes/health.py:1)

你要看懂的点：

- 每个模块暴露了哪些接口
- 每个接口依赖了哪些鉴权逻辑
- 路由层本身做得很薄，核心逻辑都下沉到了 service

这层你不需要研究太久，重点是建立“接口到 service”的映射关系。

---

### 5. 再看业务服务层

目录：

- [`backend/app/services`](E:/Agent_xiangmu/ai-agents-from-zero/backend/app/services:1)

这里是项目最核心的部分。

建议阅读顺序：

#### 5.1 认证服务

- [`auth_service.py`](E:/Agent_xiangmu/ai-agents-from-zero/backend/app/services/auth_service.py:1)

重点看：

- 注册
- 登录
- 密码校验
- token 生成

#### 5.2 知识库服务

- [`kb_service.py`](E:/Agent_xiangmu/ai-agents-from-zero/backend/app/services/kb_service.py:1)

重点看：

- 知识库 CRUD
- `can_read_kb`
- `can_write_kb`
- 知识库授权逻辑

这个文件非常重要，因为它定义了很多后续接口的权限边界。

#### 5.3 文档服务

- [`document_service.py`](E:/Agent_xiangmu/ai-agents-from-zero/backend/app/services/document_service.py:1)

重点看：

- 上传文件后如何保存
- 文件类型如何校验
- 文档解析怎么调 parser
- 文本分块怎么调 chunker
- embedding 怎么生成
- MySQL 和 Milvus 怎么同时写入

这个文件是“文档入库主链路”的核心。

#### 5.4 问答服务

- [`chat_service.py`](E:/Agent_xiangmu/ai-agents-from-zero/backend/app/services/chat_service.py:1)

重点看：

- `prepare_chat`
- `ask`
- `stream_completion`
- `save_messages`
- `_maybe_refresh_summary`
- `_build_retrieval_meta`

这个文件是“问答主链路”的核心，也是你面试时最值得重点讲的文件。

#### 5.5 设置服务

- [`setting_service.py`](E:/Agent_xiangmu/ai-agents-from-zero/backend/app/services/setting_service.py:1)
- [`runtime_config_service.py`](E:/Agent_xiangmu/ai-agents-from-zero/backend/app/services/runtime_config_service.py:1)

重点看：

- 系统设置如何存入数据库
- 检索参数如何运行时读取
- Prompt 参数如何动态生效
- reranker 开关和候选数如何生效

#### 5.6 日志与监控服务

- [`log_service.py`](E:/Agent_xiangmu/ai-agents-from-zero/backend/app/services/log_service.py:1)
- [`monitor_service.py`](E:/Agent_xiangmu/ai-agents-from-zero/backend/app/services/monitor_service.py:1)

重点看：

- 检索日志如何查询
- 生成日志如何查询
- MySQL / Milvus / Redis 健康检查怎么实现
- 监控指标怎么计算

#### 5.7 用户服务

- [`user_service.py`](E:/Agent_xiangmu/ai-agents-from-zero/backend/app/services/user_service.py:1)

重点看：

- 用户列表
- 用户管理
- 管理员视角的用户操作

---

### 6. 最后看 RAG 专用模块

目录：

- [`backend/app/rag`](E:/Agent_xiangmu/ai-agents-from-zero/backend/app/rag:1)

建议阅读顺序：

#### 6.1 文档解析

- [`parser.py`](E:/Agent_xiangmu/ai-agents-from-zero/backend/app/rag/parser.py:1)

重点看：

- 不同格式文档如何提取文本

#### 6.2 文本分块

- [`chunker.py`](E:/Agent_xiangmu/ai-agents-from-zero/backend/app/rag/chunker.py:1)

重点看：

- chunk_size / overlap 如何影响输出

#### 6.3 Embedding

- [`embeddings.py`](E:/Agent_xiangmu/ai-agents-from-zero/backend/app/rag/embeddings.py:1)

重点看：

- 本地 embedding 模型如何懒加载
- API embedding 和本地 embedding 如何切换

#### 6.4 向量库

- [`vector_store.py`](E:/Agent_xiangmu/ai-agents-from-zero/backend/app/rag/vector_store.py:1)

重点看：

- Milvus collection 如何创建
- 向量如何插入
- 如何删除文档向量
- 如何搜索

#### 6.5 检索器

- [`retriever.py`](E:/Agent_xiangmu/ai-agents-from-zero/backend/app/rag/retriever.py:1)

重点看：

- query embedding
- Milvus 向量召回
- MySQL 关键词补召回
- merge 逻辑
- reranker 接入点

#### 6.6 Reranker

- [`reranker.py`](E:/Agent_xiangmu/ai-agents-from-zero/backend/app/rag/reranker.py:1)

重点看：

- 本地 reranker 模型如何加载
- 问题和片段如何打分
- 如何重排候选结果

#### 6.7 Prompt 构建

- [`prompt_builder.py`](E:/Agent_xiangmu/ai-agents-from-zero/backend/app/rag/prompt_builder.py:1)

重点看：

- 系统提示词、历史摘要、最近消息、引用片段怎么拼接

#### 6.8 模型客户端

- [`openai_client.py`](E:/Agent_xiangmu/ai-agents-from-zero/backend/app/rag/openai_client.py:1)

重点看：

- OpenAI 兼容客户端如何初始化

---

## 二、如果你只选 5 个最关键文件，应该看哪 5 个

如果时间有限，先看这 5 个：

1. [`backend/app/core/config.py`](E:/Agent_xiangmu/ai-agents-from-zero/backend/app/core/config.py:1)
2. [`backend/app/services/document_service.py`](E:/Agent_xiangmu/ai-agents-from-zero/backend/app/services/document_service.py:1)
3. [`backend/app/services/chat_service.py`](E:/Agent_xiangmu/ai-agents-from-zero/backend/app/services/chat_service.py:1)
4. [`backend/app/rag/retriever.py`](E:/Agent_xiangmu/ai-agents-from-zero/backend/app/rag/retriever.py:1)
5. [`backend/app/rag/vector_store.py`](E:/Agent_xiangmu/ai-agents-from-zero/backend/app/rag/vector_store.py:1)

这 5 个文件几乎就能串起项目的主要技术逻辑。

---

## 三、前端应该怎么看

前端不建议一开始逐页细读，建议按业务闭环看。

### 1. 先看请求封装

- [`frontend/src/api/http.js`](E:/Agent_xiangmu/ai-agents-from-zero/frontend/src/api/http.js:1)

重点看：

- baseURL
- token 注入
- 401 / 403 统一处理

### 2. 再看问答页

- [`frontend/src/views/ChatView.vue`](E:/Agent_xiangmu/ai-agents-from-zero/frontend/src/views/ChatView.vue:1)

重点看：

- 如何发起流式问答
- 如何展示引用
- 如何展示会话历史

### 3. 再看设置页

- [`frontend/src/views/SettingsView.vue`](E:/Agent_xiangmu/ai-agents-from-zero/frontend/src/views/SettingsView.vue:1)

重点看：

- 检索参数如何由前端传给后端
- reranker 如何在页面上开关

### 4. 再看文档页和知识库页

- `DocumentsView`
- `KnowledgeBaseView`

重点看：

- 文档上传流程
- 知识库管理流程

前端理解目标不是研究 UI，而是搞懂“页面动作如何触发后端主链路”。

---

## 四、测试代码应该怎么用来反向理解项目

目录：

- [`backend/tests`](E:/Agent_xiangmu/ai-agents-from-zero/backend/tests:1)

这部分很有价值，因为测试实际上就是“系统预期行为的最短说明书”。

建议阅读顺序：

1. [`test_auth.py`](E:/Agent_xiangmu/ai-agents-from-zero/backend/tests/test_auth.py:1)
2. [`test_kbs.py`](E:/Agent_xiangmu/ai-agents-from-zero/backend/tests/test_kbs.py:1)
3. [`test_documents.py`](E:/Agent_xiangmu/ai-agents-from-zero/backend/tests/test_documents.py:1)
4. [`test_chat.py`](E:/Agent_xiangmu/ai-agents-from-zero/backend/tests/test_chat.py:1)
5. [`test_settings.py`](E:/Agent_xiangmu/ai-agents-from-zero/backend/tests/test_settings.py:1)
6. [`test_users.py`](E:/Agent_xiangmu/ai-agents-from-zero/backend/tests/test_users.py:1)
7. [`test_logs_health.py`](E:/Agent_xiangmu/ai-agents-from-zero/backend/tests/test_logs_health.py:1)

你通过测试可以快速看清：

- 哪些接口必须管理员才能调
- 哪些场景会返回 403/404/400
- 文档上传的边界条件是什么
- 会话和问答流程的预期行为是什么

---

## 五、为什么当前没有真正用到 Redis

这个问题你面试里很可能会被问到。

先说结论：

`当前项目已经接入了 Redis 依赖和健康检查，但 Redis 还没有承担核心业务链路。`

这是刻意控制 V1.0 范围后的结果，不是忘了，也不是不会。

### 5.1 Redis 当前实际做了什么

当前项目里，Redis 的存在主要体现在：

- Docker 依赖服务中已经启动
- 监控页会检查 Redis 健康状态
- 配置里已经预留了 `REDIS_URL`
- 为后续缓存、异步队列预留了基础设施

也就是说：

Redis 现在更多是“基础设施已就位”，不是“业务主链路必须依赖”。

### 5.2 为什么 V1.0 没把 Redis 真正用进主链路

主要有 4 个原因。

#### 原因 1：先把主链路跑通更重要

V1.0 最核心目标是：

- 文档入库
- 向量检索
- 问答生成
- 会话保存
- 权限控制

这些即使不依赖 Redis，也可以完整落地。

如果一开始就把缓存、异步任务、分布式状态全加进来，会明显增加复杂度。

#### 原因 2：当前并发规模还不需要 Redis 才能成立

你当前这个项目阶段主要是：

- 单机开发
- 小规模联调
- 求职演示

这种阶段下，很多 Redis 的价值还没有被真正放大。

比如：

- 高频检索缓存
- SSE 状态协调
- 任务队列调度
- 分布式限流

这些都更像 V1.1 之后的优化项。

#### 原因 3：你当前会话历史已经在 MySQL 落库

当前会话相关能力依赖的是：

- `chat_sessions`
- `chat_messages`

这让系统已经能完成：

- 历史消息保存
- 多轮上下文
- 摘要压缩

所以 Redis 在 V1.0 里不是存历史记录的必要条件。

#### 原因 4：Celery 异步任务还没有正式启用

Redis 在很多 Python 项目里最大的用途之一是：

- 给 Celery 做 broker / backend

但你当前项目虽然选型里有 Celery，实际上 V1.0 还没有把文档处理完整迁移成正式异步任务链。

所以 Redis 也就还没真正进入“核心生产角色”。

### 5.3 如果后面要把 Redis 真正用起来，最合理的方向是什么

最值得的 4 个方向：

1. 检索缓存
- 缓存高频问题的检索结果
- 降低重复 embedding 和重复 Milvus 查询

2. 问答缓存
- 对相同问题 + 相同知识库做短期缓存

3. Celery 队列
- 把文档解析、分块、embedding、入库改成异步任务

4. 限流与会话态优化
- 做接口限流
- 做分布式会话状态协调

所以正确的表达不是：

- “Redis 没用上”

而是：

- “Redis 已经作为基础设施接入，V1.0 为了先完成核心 RAG 闭环，没有把缓存和异步任务正式落到主链路，后续最优先会用于 Celery 和检索缓存。”

这个说法在面试里是合理且专业的。

---

## 六、你下一步该怎么真正掌握源码

建议你用下面这个方法。

### 第一步

按本文顺序读代码，不要跳。

### 第二步

每读完一个核心文件，就回答这 3 个问题：

1. 这个文件解决什么问题？
2. 它依赖上游什么输入？
3. 它输出给下游什么结果？

### 第三步

你自己手画两张图：

1. 文档入库流程图
2. 问答检索流程图

只要你能手画出来，说明你真的懂了。

### 第四步

对照测试代码，验证你对接口行为的理解。

---

## 七、最后一句总结

你当前这个项目的正确理解方式是：

`它已经完成了企业级 RAG V1.0 的主链路和基础工程化能力，Redis 作为基础设施已接入，但缓存和异步队列能力还处于预留阶段。`

这不是缺陷，而是阶段性取舍。
