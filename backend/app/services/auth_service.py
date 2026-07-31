from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password, verify_password
from app.models import User
from app.schemas.auth import LoginRequest, TokenResponse, UserCreate


class AuthService:
    def register(self, db: Session, payload: UserCreate) -> User:
        exists = db.scalar(select(User).where(User.username == payload.username))
        if exists:
            raise ValueError("用户名已存在")
        user = User(
            username=payload.username,
            email=payload.email,
            password_hash=hash_password(payload.password),
            is_admin=False,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user

    def login(self, db: Session, payload: LoginRequest) -> TokenResponse | None:
        user = db.scalar(select(User).where(User.username == payload.username))
        if not user or not verify_password(payload.password, user.password_hash):
            return None
        token = create_access_token(str(user.id))
        return TokenResponse(access_token=token, user=user)


auth_service = AuthService()

