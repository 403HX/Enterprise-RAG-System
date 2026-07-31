"""日志与监控接口测试。
用途：
- 验证日志接口的分页和用户隔离
- 验证健康检查与指标接口的基础返回结构
"""

from datetime import datetime


def test_user_only_sees_own_logs(client, user_factory, token_factory, kb_factory, db_session):
    owner = user_factory(username="log_owner", password="Password123!", is_admin=False)
    other = user_factory(username="log_other", password="Password123!", is_admin=False)
    kb = kb_factory(owner_id=owner.id, name="日志库")

    from app.models import GenerationLog, RetrievalLog

    db_session.add(
        RetrievalLog(
            user_id=owner.id,
            kb_id=kb.id,
            session_id=None,
            query_text="owner question",
            vector_hits=1,
            keyword_hits=0,
            final_hits=1,
            latency_ms=10,
            created_at=datetime.utcnow(),
        )
    )
    db_session.add(
        RetrievalLog(
            user_id=other.id,
            kb_id=kb.id,
            session_id=None,
            query_text="other question",
            vector_hits=1,
            keyword_hits=0,
            final_hits=1,
            latency_ms=12,
            created_at=datetime.utcnow(),
        )
    )
    db_session.add(
        GenerationLog(
            user_id=owner.id,
            kb_id=kb.id,
            session_id=None,
            question_text="owner generation",
            answer_text="answer",
            model_name="deepseek-chat",
            latency_ms=50,
            status="success",
            error_message=None,
            created_at=datetime.utcnow(),
        )
    )
    db_session.commit()

    token = token_factory(username="log_reader", password="Password123!", is_admin=False)
    del token
    login_response = client.post("/api/auth/login", json={"username": "log_owner", "password": "Password123!"})
    owner_token = login_response.json()["access_token"]

    retrieval_response = client.get("/api/logs/retrievals", headers={"Authorization": f"Bearer {owner_token}"})
    generation_response = client.get("/api/logs/generations", headers={"Authorization": f"Bearer {owner_token}"})

    assert retrieval_response.status_code == 200
    assert generation_response.status_code == 200
    retrieval_items = retrieval_response.json()["items"]
    generation_items = generation_response.json()["items"]
    assert len(retrieval_items) == 1
    assert retrieval_items[0]["query_text"] == "owner question"
    assert len(generation_items) == 1
    assert generation_items[0]["question_text"] == "owner generation"


def test_admin_can_see_all_logs(client, token_factory, user_factory, kb_factory, db_session):
    admin_token = token_factory(username="admin_logs", password="Password123!", is_admin=True)
    owner = user_factory(username="log_user_a", password="Password123!", is_admin=False)
    other = user_factory(username="log_user_b", password="Password123!", is_admin=False)
    kb = kb_factory(owner_id=owner.id, name="日志总览库")

    from app.models import RetrievalLog

    db_session.add_all(
        [
            RetrievalLog(
                user_id=owner.id,
                kb_id=kb.id,
                session_id=None,
                query_text="question a",
                vector_hits=1,
                keyword_hits=0,
                final_hits=1,
                latency_ms=10,
                created_at=datetime.utcnow(),
            ),
            RetrievalLog(
                user_id=other.id,
                kb_id=kb.id,
                session_id=None,
                query_text="question b",
                vector_hits=1,
                keyword_hits=0,
                final_hits=1,
                latency_ms=12,
                created_at=datetime.utcnow(),
            ),
        ]
    )
    db_session.commit()

    response = client.get("/api/logs/retrievals", headers={"Authorization": f"Bearer {admin_token}"})

    assert response.status_code == 200
    assert response.json()["total"] == 2


def test_health_and_metrics_endpoints_return_expected_shape(client, db_session, monkeypatch):
    from app.models import Document, GenerationLog, KnowledgeBase, User
    from app.services import monitor_service as monitor_service_module

    owner = User(username="health_owner", email="health@example.com", password_hash="x", is_admin=True)
    db_session.add(owner)
    db_session.commit()
    db_session.refresh(owner)
    db_session.add(KnowledgeBase(name="监控库", description="", owner_id=owner.id))
    db_session.add(
        Document(
            kb_id=1,
            file_name="demo.txt",
            file_ext=".txt",
            file_size=10,
            file_path="demo.txt",
            status="failed",
            retry_count=2,
            created_by=owner.id,
        )
    )
    db_session.add(
        GenerationLog(
            user_id=owner.id,
            kb_id=1,
            session_id=None,
            question_text="hello",
            answer_text="world",
            model_name="deepseek-chat",
            latency_ms=88,
            status="success",
            error_message=None,
            created_at=datetime.utcnow(),
        )
    )
    db_session.commit()

    monkeypatch.setattr(monitor_service_module, "connect_milvus", lambda: None)

    class DummyRedis:
        def ping(self):
            return True

    class DummyRedisFactory:
        @staticmethod
        def from_url(url):
            return DummyRedis()

    monkeypatch.setattr(monitor_service_module, "redis", DummyRedisFactory)

    def fake_counter(name):
        if name.endswith("hits"):
            return 2
        if name.endswith("writes"):
            return 1
        return 0

    monkeypatch.setattr(monitor_service_module, "get_counter", fake_counter)

    health_response = client.get("/api/health")
    metrics_response = client.get("/api/health/metrics")

    assert health_response.status_code == 200
    assert metrics_response.status_code == 200
    health = health_response.json()
    metrics = metrics_response.json()
    assert health["status"] in {"ok", "degraded"}
    dependency_names = {item["name"] for item in health["dependencies"]}
    assert {"mysql", "milvus", "redis"}.issubset(dependency_names)
    assert "knowledge_bases" in metrics
    assert "queued_documents" in metrics
    assert "failed_documents" in metrics
    assert "document_retry_total" in metrics
    assert "generation_logs" in metrics
    assert "avg_generation_latency_ms" in metrics
    assert "retrieval_cache_hits" in metrics
    assert "answer_cache_writes" in metrics
    assert "login_rate_limit_hits" in metrics
    assert "chat_rate_limit_hits" in metrics
