from datetime import datetime

from pydantic import BaseModel


class AskRequest(BaseModel):
    kb_id: int
    question: str
    session_id: int | None = None


class ReferenceItem(BaseModel):
    document_id: int
    file_name: str
    chunk_index: int
    content: str
    score: float


class AskResponse(BaseModel):
    session_id: int
    answer: str
    cache_hit: bool = False
    references: list[ReferenceItem]
    created_at: datetime


class SessionCreate(BaseModel):
    kb_id: int
    title: str | None = None


class SessionUpdate(BaseModel):
    title: str | None = None
    summary: str | None = None


class SessionRead(BaseModel):
    id: int
    user_id: int
    kb_id: int
    title: str | None = None
    summary: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class MessageRead(BaseModel):
    id: int
    session_id: int
    role: str
    content: str
    references_json: dict | list | None = None
    created_at: datetime

    model_config = {"from_attributes": True}
