"""会话与问答接口测试。
用途：
- 验证会话创建、隔离和问答接口基础返回
- 使用 mock 避免真实模型调用
- 验证问答限流返回 429
"""

from datetime import datetime
from types import SimpleNamespace

from app.schemas.chat import AskResponse


def test_create_and_list_sessions(client, token_factory, kb_factory, db_session):
    token = token_factory(username="chat_user", password="Password123!")

    from app.models import User

    user = db_session.query(User).filter_by(username="chat_user").one()
    kb = kb_factory(owner_id=user.id, name="会话库")
    headers = {"Authorization": f"Bearer {token}"}

    create_response = client.post("/api/chat/sessions", json={"kb_id": kb.id, "title": "我的会话"}, headers=headers)
    list_response = client.get("/api/chat/sessions", headers=headers)

    assert create_response.status_code == 200
    assert list_response.status_code == 200
    items = list_response.json()
    assert len(items) == 1
    assert items[0]["title"] == "我的会话"


def test_session_messages_are_not_visible_to_other_user(client, user_factory, kb_factory, db_session):
    owner = user_factory(username="owner_chat", password="Password123!")
    visitor = user_factory(username="visitor_chat", password="Password123!")
    kb = kb_factory(owner_id=owner.id, name="隔离会话库")

    from app.models import ChatMessage, ChatSession

    session = ChatSession(user_id=owner.id, kb_id=kb.id, title="私有会话")
    db_session.add(session)
    db_session.commit()
    db_session.refresh(session)
    db_session.add(ChatMessage(session_id=session.id, role="user", content="hello"))
    db_session.commit()

    login_response = client.post("/api/auth/login", json={"username": visitor.username, "password": "Password123!"})
    token = login_response.json()["access_token"]
    response = client.get(f"/api/chat/sessions/{session.id}/messages", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 404


def test_ask_returns_mocked_answer(client, token_factory, kb_factory, db_session, monkeypatch):
    token = token_factory(username="ask_user", password="Password123!")

    from app.models import User
    from app.services.chat_service import chat_service

    user = db_session.query(User).filter_by(username="ask_user").one()
    kb = kb_factory(owner_id=user.id, name="问答库")

    def fake_ask(db, current_user, payload):
        return AskResponse(
            session_id=123,
            answer="这是测试答案",
            cache_hit=False,
            references=[
                {
                    "document_id": 1,
                    "file_name": "guide.txt",
                    "chunk_index": 0,
                    "content": "引用内容",
                    "score": 0.95,
                }
            ],
            created_at=datetime.utcnow(),
        )

    monkeypatch.setattr(chat_service, "ask", fake_ask)

    response = client.post(
        "/api/chat/ask",
        headers={"Authorization": f"Bearer {token}"},
        json={"kb_id": kb.id, "question": "测试问题"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["session_id"] == 123
    assert data["answer"] == "这是测试答案"
    assert len(data["references"]) == 1


def test_stream_returns_mocked_events(client, token_factory, kb_factory, db_session, monkeypatch):
    token = token_factory(username="stream_user", password="Password123!")

    from app.models import ChatSession, User
    from app.services.chat_service import chat_service

    user = db_session.query(User).filter_by(username="stream_user").one()
    kb = kb_factory(owner_id=user.id, name="流式问答库")
    session = ChatSession(user_id=user.id, kb_id=kb.id, title="流式会话")
    db_session.add(session)
    db_session.commit()
    db_session.refresh(session)

    monkeypatch.setattr(
        chat_service,
        "prepare_chat",
        lambda db, current_user, payload: (
            session,
            [{"document_id": 1, "file_name": "guide.txt", "chunk_index": 0, "content": "引用内容", "score": 0.9}],
            [{"role": "user", "content": payload.question}],
            {"vector_hits": 1, "keyword_hits": 0, "final_hits": 1, "latency_ms": 0, "cache_hit": False},
        ),
    )

    def fake_stream_completion(db, prompt):
        yield SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content="你好"))])
        yield SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content="，世界"))])

    monkeypatch.setattr(chat_service, "get_cached_answer", lambda db, kb_id, prompt: None)
    monkeypatch.setattr(chat_service, "stream_completion", fake_stream_completion)
    monkeypatch.setattr(chat_service, "cache_answer", lambda db, kb_id, prompt, answer: None)
    monkeypatch.setattr(chat_service, "create_stream_logs", lambda **kwargs: None)

    response = client.post(
        "/api/chat/ask/stream",
        headers={"Authorization": f"Bearer {token}"},
        json={"kb_id": kb.id, "question": "你好？"},
    )

    assert response.status_code == 200
    body = response.text
    assert "event: meta" in body
    assert "event: delta" in body
    assert "你好" in body
    assert "event: done" in body


def test_ask_rate_limited_returns_429(client, token_factory, kb_factory, db_session, monkeypatch):
    token = token_factory(username="limited_user", password="Password123!")

    from app.api.routes import chat as chat_routes
    from app.models import GenerationLog, RetrievalLog, User

    user = db_session.query(User).filter_by(username="limited_user").one()
    kb = kb_factory(owner_id=user.id, name="限流测试库")

    def raise_limited(request, user_id, db):
        raise chat_routes.HTTPException(status_code=429, detail="问答请求过于频繁，请稍后再试")

    monkeypatch.setattr(chat_routes, "enforce_chat_rate_limit", raise_limited)

    response = client.post(
        "/api/chat/ask",
        headers={"Authorization": f"Bearer {token}"},
        json={"kb_id": kb.id, "question": "测试问题"},
    )

    assert response.status_code == 429
    retrieval_log = db_session.query(RetrievalLog).order_by(RetrievalLog.id.desc()).first()
    generation_log = db_session.query(GenerationLog).order_by(GenerationLog.id.desc()).first()
    assert retrieval_log is not None
    assert retrieval_log.status == "rate_limited"
    assert retrieval_log.error_message == "问答请求过于频繁，请稍后再试"
    assert generation_log is not None
    assert generation_log.status == "rate_limited"
    assert generation_log.error_message == "问答请求过于频繁，请稍后再试"
