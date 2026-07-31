from pathlib import Path
from uuid import uuid4

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.cache import invalidate_answer_cache, invalidate_retrieval_cache
from app.core.config import settings
from app.core.db import SessionLocal
from app.models import Document, DocumentChunk, KnowledgeBase
from app.rag.chunker import chunk_text
from app.rag.embeddings import embed_texts
from app.rag.parser import parse_document
from app.rag.vector_store import delete_document_chunks, ensure_collection, upsert_chunks
from app.services.kb_service import kb_service
from app.services.runtime_config_service import runtime_config_service


class DocumentService:
    allowed_extensions = {".pdf", ".docx", ".txt", ".md", ".html", ".htm", ".xlsx"}

    async def create_document(self, db: Session, current_user, kb_id: int, file) -> Document:
        kb = db.get(KnowledgeBase, kb_id)
        if not kb:
            raise ValueError("知识库不存在")
        if not kb_service.can_write_kb(db, current_user, kb):
            raise PermissionError("无权上传到该知识库")

        suffix = Path(file.filename).suffix.lower()
        if suffix not in self.allowed_extensions:
            raise ValueError(f"暂不支持该文件类型: {suffix or 'unknown'}")

        target_name = f"{uuid4().hex}{suffix}"
        target_path = settings.upload_path / target_name
        content = await file.read()
        target_path.write_bytes(content)

        document = Document(
            kb_id=kb_id,
            file_name=file.filename,
            file_ext=suffix,
            file_size=len(content),
            file_path=str(target_path),
            created_by=current_user.id,
            status="queued",
            retry_count=0,
        )
        db.add(document)
        db.commit()
        db.refresh(document)
        return document

    async def create_documents(self, db: Session, current_user, kb_id: int, files) -> list[Document]:
        items: list[Document] = []
        for file in files:
            items.append(await self.create_document(db, current_user, kb_id, file))
        return items

    def list_documents(self, db: Session, current_user, kb_id: int | None):
        stmt = select(Document).order_by(Document.created_at.desc())
        if not current_user.is_admin:
            allowed_kb_ids = [kb.id for kb in kb_service.list_kbs(db, current_user)]
            stmt = stmt.where(Document.kb_id.in_(allowed_kb_ids or [-1]))
        if kb_id:
            stmt = stmt.where(Document.kb_id == kb_id)
        return db.scalars(stmt).all()

    def get_document(self, db: Session, current_user, document_id: int, require_write: bool = False) -> Document:
        document = db.get(Document, document_id)
        if not document:
            raise ValueError("文档不存在")
        kb = db.get(KnowledgeBase, document.kb_id)
        if not kb:
            raise ValueError("知识库不存在")
        allowed = kb_service.can_write_kb(db, current_user, kb) if require_write else kb_service.can_read_kb(db, current_user, kb)
        if not allowed:
            raise PermissionError("无权访问该文档")
        return document

    def list_document_chunks(self, db: Session, current_user, document_id: int):
        document = self.get_document(db, current_user, document_id, require_write=False)
        return db.scalars(
            select(DocumentChunk).where(DocumentChunk.document_id == document.id).order_by(DocumentChunk.chunk_index.asc())
        ).all()

    def reprocess_document(self, db: Session, current_user, document_id: int) -> Document:
        document = self.get_document(db, current_user, document_id, require_write=True)
        document.status = "queued"
        document.error_message = None
        document.chunk_count = 0
        document.retry_count += 1
        db.commit()
        db.refresh(document)
        invalidate_retrieval_cache(document.kb_id)
        invalidate_answer_cache(document.kb_id)
        return document

    def mark_task_dispatch(self, db: Session, document_id: int, task_source: str) -> None:
        document = db.get(Document, document_id)
        if not document:
            return
        document.task_source = task_source
        db.commit()

    def reprocess_documents(self, db: Session, current_user, document_ids: list[int]) -> list[Document]:
        items: list[Document] = []
        for document_id in document_ids:
            items.append(self.reprocess_document(db, current_user, document_id))
        return items

    def delete_document(self, db: Session, current_user, document_id: int) -> None:
        document = self.get_document(db, current_user, document_id, require_write=True)
        delete_document_chunks(document.id)
        db.execute(delete(DocumentChunk).where(DocumentChunk.document_id == document.id))
        file_path = Path(document.file_path)
        if file_path.exists():
            file_path.unlink()
        db.delete(document)
        db.commit()
        invalidate_retrieval_cache(document.kb_id)
        invalidate_answer_cache(document.kb_id)

    def process_document(self, document_id: int) -> None:
        db = SessionLocal()
        try:
            document = db.get(Document, document_id)
            if not document:
                return

            document.status = "parsing"
            document.error_message = None
            db.commit()

            retrieval_config = runtime_config_service.get_retrieval_config(db)
            text = parse_document(document.file_path)
            chunks = chunk_text(
                text,
                chunk_size=retrieval_config["chunk_size"],
                overlap=retrieval_config["chunk_overlap"],
            )
            if not chunks:
                raise ValueError("文档解析后没有可用文本")

            document.status = "embedding"
            db.commit()

            vectors = embed_texts(chunks)
            ensure_collection(len(vectors[0]))

            delete_document_chunks(document.id)
            db.execute(delete(DocumentChunk).where(DocumentChunk.document_id == document.id))

            points: list[dict] = []
            chunk_rows: list[DocumentChunk] = []
            for index, (chunk, vector) in enumerate(zip(chunks, vectors)):
                point_id = uuid4().hex
                points.append(
                    {
                        "id": point_id,
                        "vector": vector,
                        "payload": {
                            "document_id": document.id,
                            "kb_id": document.kb_id,
                            "file_name": document.file_name,
                            "chunk_index": index,
                            "content": chunk,
                        },
                    }
                )
                chunk_rows.append(
                    DocumentChunk(
                        document_id=document.id,
                        kb_id=document.kb_id,
                        chunk_index=index,
                        chunk_text=chunk,
                        milvus_point_id=point_id,
                    )
                )

            upsert_chunks(points)
            db.add_all(chunk_rows)
            document.status = "done"
            document.chunk_count = len(chunk_rows)
            db.commit()
            invalidate_retrieval_cache(document.kb_id)
            invalidate_answer_cache(document.kb_id)
        except Exception as exc:  # noqa: BLE001
            document = db.get(Document, document_id)
            if document:
                document.status = "failed"
                document.error_message = str(exc)
                db.commit()
        finally:
            db.close()


document_service = DocumentService()
