from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import ModelConfig, SystemSetting
from app.schemas.setting import ModelConfigCreate, ModelConfigUpdate


class SettingService:
    def list_model_configs(self, db: Session):
        return db.scalars(select(ModelConfig).order_by(ModelConfig.created_at.desc())).all()

    def create_model_config(self, db: Session, payload: ModelConfigCreate):
        if payload.is_default:
            self._clear_default_flag(db, payload.model_type)
        model = ModelConfig(**payload.model_dump())
        db.add(model)
        db.commit()
        db.refresh(model)
        return model

    def update_model_config(self, db: Session, model_id: int, payload: ModelConfigUpdate):
        model = db.get(ModelConfig, model_id)
        if not model:
            raise ValueError("模型配置不存在")

        data = payload.model_dump(exclude_unset=True)
        if data.get("is_default") is True:
            self._clear_default_flag(db, model.model_type)

        for key, value in data.items():
            setattr(model, key, value)
        db.commit()
        db.refresh(model)
        return model

    def delete_model_config(self, db: Session, model_id: int) -> None:
        model = db.get(ModelConfig, model_id)
        if not model:
            raise ValueError("模型配置不存在")
        db.delete(model)
        db.commit()

    def list_settings_bundle(self, db: Session):
        retrieval_default = {
            "top_k": settings.top_k,
            "chunk_size": settings.chunk_size,
            "chunk_overlap": settings.chunk_overlap,
            "use_reranker": settings.enable_reranker,
            "rerank_candidate_count": settings.rerank_candidate_count,
            "use_retrieval_cache": settings.enable_retrieval_cache,
            "retrieval_cache_ttl_seconds": settings.retrieval_cache_ttl_seconds,
            "use_answer_cache": settings.enable_answer_cache,
            "answer_cache_ttl_seconds": settings.answer_cache_ttl_seconds,
            "use_rate_limit": settings.enable_rate_limit,
            "login_rate_limit": settings.login_rate_limit,
            "login_rate_limit_window_seconds": settings.login_rate_limit_window_seconds,
            "chat_rate_limit": settings.chat_rate_limit,
            "chat_rate_limit_window_seconds": settings.chat_rate_limit_window_seconds,
        }
        prompt_default = {
            "system_prompt": "",
            "summary_trigger_messages": 12,
            "summary_keep_recent": 6,
        }

        retrieval = self._get_or_create_setting(
            db,
            "retrieval",
            retrieval_default,
            "检索与分块相关配置",
        )
        prompt = self._get_or_create_setting(
            db,
            "prompt",
            prompt_default,
            "Prompt 相关配置",
        )
        return {
            "retrieval": {**retrieval_default, **(retrieval.setting_value or {})},
            "prompt": {**prompt_default, **(prompt.setting_value or {})},
        }

    def update_setting(self, db: Session, setting_key: str, setting_value: dict, description: str | None = None):
        setting = self._get_or_create_setting(db, setting_key, setting_value, description)
        setting.setting_value = setting_value
        if description is not None:
            setting.description = description
        db.commit()
        db.refresh(setting)
        return setting

    def _get_or_create_setting(self, db: Session, key: str, default_value: dict, description: str | None):
        setting = db.scalar(select(SystemSetting).where(SystemSetting.setting_key == key))
        if setting:
            return setting
        setting = SystemSetting(setting_key=key, setting_value=default_value, description=description)
        db.add(setting)
        db.commit()
        db.refresh(setting)
        return setting

    def _clear_default_flag(self, db: Session, model_type: str):
        models = db.scalars(select(ModelConfig).where(ModelConfig.model_type == model_type)).all()
        for item in models:
            item.is_default = False


setting_service = SettingService()
