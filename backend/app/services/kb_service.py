from pathlib import Path

from sqlalchemy import delete, or_, select
from sqlalchemy.orm import Session

from app.models import ChatMessage, ChatSession, Document, DocumentChunk, KBPermission, KnowledgeBase, User
from app.rag.vector_store import delete_document_chunks
from app.schemas.kb import KBCreate, KBUpdate


class KBService:
    def list_kbs(self, db: Session, current_user):
        if current_user.is_admin:
            stmt = select(KnowledgeBase)
        else:
            stmt = (
                select(KnowledgeBase)
                .outerjoin(KBPermission, KBPermission.kb_id == KnowledgeBase.id)
                .where(
                    or_(
                        KnowledgeBase.owner_id == current_user.id,
                        KBPermission.user_id == current_user.id,
                    )
                )
                .distinct()
            )
        return db.scalars(stmt.order_by(KnowledgeBase.created_at.desc())).all()

    def create_kb(self, db: Session, current_user, payload: KBCreate):
        kb = KnowledgeBase(name=payload.name, description=payload.description, owner_id=current_user.id)
        db.add(kb)
        db.commit()
        db.refresh(kb)
        return kb

    def get_kb(self, db: Session, current_user, kb_id: int):
        kb = db.get(KnowledgeBase, kb_id)
        if not kb:
            return None
        if self.can_read_kb(db, current_user, kb):
            return kb
        raise PermissionError("无权访问该知识库")

    def update_kb(self, db: Session, current_user, kb_id: int, payload: KBUpdate):
        kb = db.get(KnowledgeBase, kb_id)
        if not kb:
            return None
        if not self.can_write_kb(db, current_user, kb):
            raise PermissionError("无权修改该知识库")
        if payload.name is not None:
            kb.name = payload.name
        if payload.description is not None:
            kb.description = payload.description
        db.commit()
        db.refresh(kb)
        return kb

    def delete_kb(self, db: Session, current_user, kb_id: int) -> None:
        kb = db.get(KnowledgeBase, kb_id)
        if not kb:
            raise ValueError("知识库不存在")
        if not self.can_write_kb(db, current_user, kb):
            raise PermissionError("无权删除该知识库")

        documents = db.scalars(select(Document).where(Document.kb_id == kb_id)).all()
        for document in documents:
            delete_document_chunks(document.id)
            db.execute(delete(DocumentChunk).where(DocumentChunk.document_id == document.id))
            file_path = Path(document.file_path)
            if file_path.exists():
                file_path.unlink()

        session_ids = db.scalars(select(ChatSession.id).where(ChatSession.kb_id == kb_id)).all()
        if session_ids:
            db.execute(delete(ChatMessage).where(ChatMessage.session_id.in_(session_ids)))
        db.execute(delete(ChatSession).where(ChatSession.kb_id == kb_id))
        db.execute(delete(Document).where(Document.kb_id == kb_id))
        db.execute(delete(KBPermission).where(KBPermission.kb_id == kb_id))
        db.delete(kb)
        db.commit()

    def list_permissions(self, db: Session, current_user, kb_id: int):
        kb = db.get(KnowledgeBase, kb_id)
        if not kb:
            raise ValueError("知识库不存在")
        if not self.can_write_kb(db, current_user, kb):
            raise PermissionError("无权查看授权列表")
        return db.scalars(select(KBPermission).where(KBPermission.kb_id == kb_id).order_by(KBPermission.created_at.desc())).all()

    def grant_permission(self, db: Session, current_user, kb_id: int, user_id: int, can_read: bool, can_write: bool):
        kb = db.get(KnowledgeBase, kb_id)
        if not kb:
            raise ValueError("知识库不存在")
        if not self.can_write_kb(db, current_user, kb):
            raise PermissionError("无权管理该知识库授权")
        user = db.get(User, user_id)
        if not user:
            raise ValueError("用户不存在")
        permission = db.scalar(select(KBPermission).where(KBPermission.kb_id == kb_id, KBPermission.user_id == user_id))
        if not permission:
            permission = KBPermission(kb_id=kb_id, user_id=user_id, can_read=can_read, can_write=can_write)
            db.add(permission)
        else:
            permission.can_read = can_read
            permission.can_write = can_write
        db.commit()
        db.refresh(permission)
        return permission

    def revoke_permission(self, db: Session, current_user, kb_id: int, permission_id: int):
        kb = db.get(KnowledgeBase, kb_id)
        if not kb:
            raise ValueError("知识库不存在")
        if not self.can_write_kb(db, current_user, kb):
            raise PermissionError("无权管理该知识库授权")
        permission = db.get(KBPermission, permission_id)
        if not permission or permission.kb_id != kb_id:
            raise ValueError("授权记录不存在")
        db.delete(permission)
        db.commit()

    def can_read_kb(self, db: Session, current_user, kb: KnowledgeBase) -> bool:
        if current_user.is_admin or kb.owner_id == current_user.id:
            return True
        permission = db.scalar(
            select(KBPermission).where(KBPermission.kb_id == kb.id, KBPermission.user_id == current_user.id)
        )
        return bool(permission and permission.can_read)

    def can_write_kb(self, db: Session, current_user, kb: KnowledgeBase) -> bool:
        if current_user.is_admin or kb.owner_id == current_user.id:
            return True
        permission = db.scalar(
            select(KBPermission).where(KBPermission.kb_id == kb.id, KBPermission.user_id == current_user.id)
        )
        return bool(permission and permission.can_write)


kb_service = KBService()
