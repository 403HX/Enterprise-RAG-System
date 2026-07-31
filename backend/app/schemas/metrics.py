from pydantic import BaseModel


class HealthDependencyRead(BaseModel):
    name: str
    status: str
    detail: str | None = None


class HealthRead(BaseModel):
    status: str
    app: str
    env: str
    dependencies: list[HealthDependencyRead]


class MetricsRead(BaseModel):
    knowledge_bases: int
    documents: int
    queued_documents: int
    failed_documents: int
    document_retry_total: int
    document_chunks: int
    chat_sessions: int
    chat_messages: int
    retrieval_logs: int
    generation_logs: int
    failed_generations: int
    generation_last_24h: int
    avg_generation_latency_ms: int
    retrieval_cache_hits: int
    retrieval_cache_writes: int
    answer_cache_hits: int
    answer_cache_writes: int
    login_rate_limit_hits: int
    chat_rate_limit_hits: int
    active_model_configs: int
