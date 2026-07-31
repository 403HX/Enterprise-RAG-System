from sqlalchemy import select

from app import models  # noqa: F401
from app.core.config import settings
from app.core.db import Base, SessionLocal, engine
from app.core.security import hash_password
from app.models import User


def main():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        existing = db.scalar(select(User).where(User.username == settings.init_admin_username))
        if existing:
            print(f"admin user already exists: {existing.username}")
            return

        user = User(
            username=settings.init_admin_username,
            email=settings.init_admin_email,
            password_hash=hash_password(settings.init_admin_password),
            is_admin=True,
        )
        db.add(user)
        db.commit()
        print(f"created admin user: {user.username}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
