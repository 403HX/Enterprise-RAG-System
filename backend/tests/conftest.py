"""测试基础设施。

用途：
- 为后端接口测试提供独立 SQLite 数据库
- 覆盖 FastAPI 的数据库依赖，避免测试误连本地 MySQL
- 提供创建用户、登录取 token 等通用辅助函数
"""

from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.db import Base, get_db
from app.main import app
from app.models import KBPermission, KnowledgeBase, User
from app.core.config import settings
from app.core.security import hash_password


@pytest.fixture()
def db_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def client(db_session) -> Generator[TestClient, None, None]:
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture(autouse=True)
def disable_rate_limit_for_tests():
    original = settings.enable_rate_limit
    settings.enable_rate_limit = False
    try:
        yield
    finally:
        settings.enable_rate_limit = original


def create_user(db_session, *, username: str, password: str, is_admin: bool = False, email: str | None = None) -> User:
    user = User(
        username=username,
        email=email,
        password_hash=hash_password(password),
        is_admin=is_admin,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


def login_and_get_token(client: TestClient, username: str, password: str) -> str:
    response = client.post("/api/auth/login", json={"username": username, "password": password})
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def create_kb(db_session, *, owner_id: int, name: str = "测试知识库", description: str = "") -> KnowledgeBase:
    kb = KnowledgeBase(name=name, description=description, owner_id=owner_id)
    db_session.add(kb)
    db_session.commit()
    db_session.refresh(kb)
    return kb


def grant_kb_permission(
    db_session,
    *,
    kb_id: int,
    user_id: int,
    can_read: bool = True,
    can_write: bool = False,
) -> KBPermission:
    permission = KBPermission(
        kb_id=kb_id,
        user_id=user_id,
        can_read=can_read,
        can_write=can_write,
    )
    db_session.add(permission)
    db_session.commit()
    db_session.refresh(permission)
    return permission


@pytest.fixture()
def user_factory(db_session):
    def factory(*, username: str, password: str = "Password123!", is_admin: bool = False, email: str | None = None):
        return create_user(
            db_session,
            username=username,
            password=password,
            is_admin=is_admin,
            email=email,
        )

    return factory


@pytest.fixture()
def token_factory(client: TestClient, user_factory):
    def factory(*, username: str, password: str = "Password123!", is_admin: bool = False):
        user_factory(username=username, password=password, is_admin=is_admin)
        return login_and_get_token(client, username, password)

    return factory


@pytest.fixture()
def kb_factory(db_session):
    def factory(*, owner_id: int, name: str = "测试知识库", description: str = ""):
        return create_kb(db_session, owner_id=owner_id, name=name, description=description)

    return factory


@pytest.fixture()
def permission_factory(db_session):
    def factory(*, kb_id: int, user_id: int, can_read: bool = True, can_write: bool = False):
        return grant_kb_permission(
            db_session,
            kb_id=kb_id,
            user_id=user_id,
            can_read=can_read,
            can_write=can_write,
        )

    return factory
