from datetime import datetime

from pydantic import BaseModel


class PaginationQuery(BaseModel):
    page: int = 1
    page_size: int = 10


class PaginatedResponse(BaseModel):
    items: list
    total: int
    page: int
    page_size: int


class RetrievalLogRead(BaseModel):
    id: int
    session_id: int | None = None
    user_id: int
    kb_id: int
    query_text: str
    vector_hits: int
    keyword_hits: int
    final_hits: int
    latency_ms: int
    cache_hit: bool = False
    status: str
    error_message: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class GenerationLogRead(BaseModel):
    id: int
    session_id: int | None = None
    user_id: int
    kb_id: int
    question_text: str
    answer_text: str | None = None
    model_name: str
    latency_ms: int
    cache_hit: bool = False
    status: str
    error_message: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}
