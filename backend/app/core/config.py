from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "企业内部知识库RAG系统1.0"
    app_env: str = "dev"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    auto_create_tables: bool = False
    secret_key: str = "change-me"
    access_token_expire_minutes: int = 1440
    init_admin_username: str = "admin"
    init_admin_email: str = "admin@example.com"
    init_admin_password: str = "ChangeMe123!"

    mysql_host: str = "127.0.0.1"
    mysql_port: int = 3306
    mysql_db: str = "rag_system"
    mysql_user: str = "rag_user"
    mysql_password: str = "rag_pass"

    milvus_host: str = "127.0.0.1"
    milvus_port: int = 19530
    milvus_collection: str = "rag_chunks"

    redis_url: str = "redis://127.0.0.1:6379/0"

    openai_api_key: str = Field(default="")
    openai_base_url: str = "https://api.openai.com/v1"
    chat_model: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-small"
    local_embedding_model_dir: str = "../models/bge-small-zh-v1.5"
    prefer_local_embedding: bool = True
    enable_reranker: bool = True
    local_rerank_model_dir: str = "../modle_rerank/rerank"
    rerank_candidate_count: int = 12
    enable_retrieval_cache: bool = True
    retrieval_cache_ttl_seconds: int = 900
    enable_answer_cache: bool = True
    answer_cache_ttl_seconds: int = 1800
    enable_celery_tasks: bool = True
    enable_rate_limit: bool = True
    login_rate_limit: int = 10
    login_rate_limit_window_seconds: int = 60
    chat_rate_limit: int = 20
    chat_rate_limit_window_seconds: int = 60

    upload_dir: str = "storage/uploads"
    chunk_size: int = 500
    chunk_overlap: int = 100
    top_k: int = 6
    cors_origins_raw: str = Field(default="http://localhost:5173,http://127.0.0.1:5173", alias="CORS_ORIGINS")

    @property
    def database_url(self) -> str:
        return (
            f"mysql+pymysql://{self.mysql_user}:{self.mysql_password}"
            f"@{self.mysql_host}:{self.mysql_port}/{self.mysql_db}?charset=utf8mb4"
        )

    @property
    def upload_path(self) -> Path:
        path = BASE_DIR / self.upload_dir
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def local_embedding_model_path(self) -> Path:
        return (BASE_DIR / self.local_embedding_model_dir).resolve()

    @property
    def local_rerank_model_path(self) -> Path:
        return (BASE_DIR / self.local_rerank_model_dir).resolve()

    @property
    def cors_origins(self) -> list[str]:
        return [item.strip() for item in self.cors_origins_raw.split(",") if item.strip()]


settings = Settings()
