from datetime import datetime, timedelta

import redis
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.core.cache import get_counter
from app.core.config import settings
from app.models import (
    ChatMessage,
    ChatSession,
    Document,
    DocumentChunk,
    GenerationLog,
    KnowledgeBase,
    ModelConfig,
    RetrievalLog,
)
from app.rag.vector_store import connect_milvus


class MonitorService:
    def get_health(self, db: Session):
        dependencies = []

        try:
            db.execute(text("SELECT 1"))
            dependencies.append({"name": "mysql", "status": "ok", "detail": settings.mysql_db})
        except Exception as exc:  # noqa: BLE001
            dependencies.append({"name": "mysql", "status": "error", "detail": str(exc)})

        try:
            connect_milvus()
            dependencies.append({"name": "milvus", "status": "ok", "detail": settings.milvus_collection})
        except Exception as exc:  # noqa: BLE001
            dependencies.append({"name": "milvus", "status": "error", "detail": str(exc)})

        try:
            redis.from_url(settings.redis_url).ping()
            dependencies.append({"name": "redis", "status": "ok", "detail": settings.redis_url})
        except Exception as exc:  # noqa: BLE001
            dependencies.append({"name": "redis", "status": "error", "detail": str(exc)})

        overall = "ok" if all(item["status"] == "ok" for item in dependencies) else "degraded"
        return {
            "status": overall,
            "app": settings.app_name,
            "env": settings.app_env,
            "dependencies": dependencies,
        }

    def get_metrics(self, db: Session):
        last_24h = datetime.utcnow() - timedelta(hours=24)
        avg_latency = db.scalar(select(func.avg(GenerationLog.latency_ms)).where(GenerationLog.status == "success")) or 0
        return {
            "knowledge_bases": db.scalar(select(func.count()).select_from(KnowledgeBase)) or 0,
            "documents": db.scalar(select(func.count()).select_from(Document)) or 0,
            "queued_documents": db.scalar(
                select(func.count()).select_from(Document).where(Document.status.in_(["queued", "parsing", "embedding"]))
            )
            or 0,
            "failed_documents": db.scalar(
                select(func.count()).select_from(Document).where(Document.status == "failed")
            )
            or 0,
            "document_retry_total": db.scalar(select(func.coalesce(func.sum(Document.retry_count), 0)).select_from(Document))
            or 0,
            "document_chunks": db.scalar(select(func.count()).select_from(DocumentChunk)) or 0,
            "chat_sessions": db.scalar(select(func.count()).select_from(ChatSession)) or 0,
            "chat_messages": db.scalar(select(func.count()).select_from(ChatMessage)) or 0,
            "retrieval_logs": db.scalar(select(func.count()).select_from(RetrievalLog)) or 0,
            "generation_logs": db.scalar(select(func.count()).select_from(GenerationLog)) or 0,
            "failed_generations": db.scalar(
                select(func.count()).select_from(GenerationLog).where(GenerationLog.status != "success")
            )
            or 0,
            "generation_last_24h": db.scalar(
                select(func.count()).select_from(GenerationLog).where(GenerationLog.created_at >= last_24h)
            )
            or 0,
            "avg_generation_latency_ms": int(avg_latency),
            "retrieval_cache_hits": get_counter("retrieval_cache_hits"),
            "retrieval_cache_writes": get_counter("retrieval_cache_writes"),
            "answer_cache_hits": get_counter("answer_cache_hits"),
            "answer_cache_writes": get_counter("answer_cache_writes"),
            "login_rate_limit_hits": get_counter("login_rate_limit_hits"),
            "chat_rate_limit_hits": get_counter("chat_rate_limit_hits"),
            "active_model_configs": db.scalar(
                select(func.count()).select_from(ModelConfig).where(ModelConfig.is_active.is_(True))
            )
            or 0,
        }


monitor_service = MonitorService()
