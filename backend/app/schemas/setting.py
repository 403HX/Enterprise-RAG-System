from datetime import datetime

from pydantic import BaseModel, Field


class ModelConfigCreate(BaseModel):
    model_type: str
    provider: str
    model_name: str
    base_url: str | None = None
    api_key: str | None = None
    is_active: bool = True
    is_default: bool = False
    extra_config: dict | None = None


class ModelConfigUpdate(BaseModel):
    provider: str | None = None
    model_name: str | None = None
    base_url: str | None = None
    api_key: str | None = None
    is_active: bool | None = None
    is_default: bool | None = None
    extra_config: dict | None = None


class ModelConfigRead(BaseModel):
    id: int
    model_type: str
    provider: str
    model_name: str
    base_url: str | None = None
    api_key: str | None = None
    is_active: bool
    is_default: bool
    extra_config: dict | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class RetrievalSettingPayload(BaseModel):
    top_k: int = Field(default=6, ge=1, le=20)
    chunk_size: int = Field(default=500, ge=100, le=4000)
    chunk_overlap: int = Field(default=100, ge=0, le=1000)
    use_reranker: bool = True
    rerank_candidate_count: int = Field(default=12, ge=1, le=100)
    use_retrieval_cache: bool = True
    retrieval_cache_ttl_seconds: int = Field(default=900, ge=30, le=86400)
    use_answer_cache: bool = True
    answer_cache_ttl_seconds: int = Field(default=1800, ge=30, le=86400)
    use_rate_limit: bool = True
    login_rate_limit: int = Field(default=10, ge=1, le=1000)
    login_rate_limit_window_seconds: int = Field(default=60, ge=1, le=86400)
    chat_rate_limit: int = Field(default=20, ge=1, le=1000)
    chat_rate_limit_window_seconds: int = Field(default=60, ge=1, le=86400)


class PromptSettingPayload(BaseModel):
    system_prompt: str = ""
    summary_trigger_messages: int = Field(default=12, ge=4, le=100)
    summary_keep_recent: int = Field(default=6, ge=2, le=30)


class SettingItemRead(BaseModel):
    id: int
    setting_key: str
    setting_value: dict
    description: str | None = None
    updated_at: datetime

    model_config = {"from_attributes": True}


class SettingsBundleRead(BaseModel):
    retrieval: dict
    prompt: dict
