from datetime import datetime

from pydantic import BaseModel


class DocumentRead(BaseModel):
    id: int
    kb_id: int
    file_name: str
    file_ext: str
    file_size: int
    status: str
    error_message: str | None = None
    chunk_count: int
    retry_count: int
    task_source: str | None = None
    created_by: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class DocumentChunkRead(BaseModel):
    id: int
    document_id: int
    kb_id: int
    chunk_index: int
    chunk_text: str
    milvus_point_id: str
    created_at: datetime

    model_config = {"from_attributes": True}


class BatchDocumentRead(BaseModel):
    items: list[DocumentRead]
