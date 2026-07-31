from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import User


class UserService:
    def list_users(self, db: Session):
        return db.scalars(select(User).order_by(User.created_at.desc())).all()

    def update_admin_status(self, db: Session, user_id: int, is_admin: bool):
        user = db.get(User, user_id)
        if not user:
            raise ValueError("用户不存在")
        user.is_admin = is_admin
        db.commit()
        db.refresh(user)
        return user


user_service = UserService()
