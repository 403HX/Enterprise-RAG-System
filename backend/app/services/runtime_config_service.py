from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import ModelConfig, SystemSetting


class RuntimeConfigService:
    def get_retrieval_config(self, db: Session) -> dict:
        setting = db.scalar(select(SystemSetting).where(SystemSetting.setting_key == "retrieval"))
        value = setting.setting_value if setting else {}
        return {
            "top_k": int(value.get("top_k", settings.top_k)),
            "chunk_size": int(value.get("chunk_size", settings.chunk_size)),
            "chunk_overlap": int(value.get("chunk_overlap", settings.chunk_overlap)),
            "use_reranker": bool(value.get("use_reranker", settings.enable_reranker)),
            "rerank_candidate_count": int(value.get("rerank_candidate_count", settings.rerank_candidate_count)),
            "use_retrieval_cache": bool(value.get("use_retrieval_cache", settings.enable_retrieval_cache)),
            "retrieval_cache_ttl_seconds": int(
                value.get("retrieval_cache_ttl_seconds", settings.retrieval_cache_ttl_seconds)
            ),
            "use_answer_cache": bool(value.get("use_answer_cache", settings.enable_answer_cache)),
            "answer_cache_ttl_seconds": int(value.get("answer_cache_ttl_seconds", settings.answer_cache_ttl_seconds)),
            "use_rate_limit": bool(value.get("use_rate_limit", settings.enable_rate_limit)),
            "login_rate_limit": int(value.get("login_rate_limit", settings.login_rate_limit)),
            "login_rate_limit_window_seconds": int(
                value.get("login_rate_limit_window_seconds", settings.login_rate_limit_window_seconds)
            ),
            "chat_rate_limit": int(value.get("chat_rate_limit", settings.chat_rate_limit)),
            "chat_rate_limit_window_seconds": int(
                value.get("chat_rate_limit_window_seconds", settings.chat_rate_limit_window_seconds)
            ),
        }

    def get_prompt_config(self, db: Session) -> dict:
        setting = db.scalar(select(SystemSetting).where(SystemSetting.setting_key == "prompt"))
        value = setting.setting_value if setting else {}
        return {
            "system_prompt": value.get("system_prompt", ""),
            "summary_trigger_messages": int(value.get("summary_trigger_messages", 12)),
            "summary_keep_recent": int(value.get("summary_keep_recent", 6)),
        }

    def get_active_model(self, db: Session, model_type: str) -> ModelConfig | None:
        default_model = db.scalar(
            select(ModelConfig)
            .where(ModelConfig.model_type == model_type, ModelConfig.is_active.is_(True), ModelConfig.is_default.is_(True))
        )
        if default_model:
            return default_model
        return db.scalar(select(ModelConfig).where(ModelConfig.model_type == model_type, ModelConfig.is_active.is_(True)))


runtime_config_service = RuntimeConfigService()
