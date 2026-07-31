from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import GenerationLog, RetrievalLog


class LogService:
    def list_retrieval_logs(self, db: Session, current_user, page: int, page_size: int):
        stmt = select(RetrievalLog)
        count_stmt = select(func.count()).select_from(RetrievalLog)
        if not current_user.is_admin:
            stmt = stmt.where(RetrievalLog.user_id == current_user.id)
            count_stmt = count_stmt.where(RetrievalLog.user_id == current_user.id)

        total = db.scalar(count_stmt) or 0
        items = db.scalars(
            stmt.order_by(RetrievalLog.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
        ).all()
        return {"items": items, "total": total, "page": page, "page_size": page_size}

    def list_generation_logs(self, db: Session, current_user, page: int, page_size: int):
        stmt = select(GenerationLog)
        count_stmt = select(func.count()).select_from(GenerationLog)
        if not current_user.is_admin:
            stmt = stmt.where(GenerationLog.user_id == current_user.id)
            count_stmt = count_stmt.where(GenerationLog.user_id == current_user.id)

        total = db.scalar(count_stmt) or 0
        items = db.scalars(
            stmt.order_by(GenerationLog.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
        ).all()
        return {"items": items, "total": total, "page": page, "page_size": page_size}


log_service = LogService()
