"""文档接口测试。
用途：
- 验证文档上传权限和基础校验
- 覆盖任务来源和重试次数字段
"""

from io import BytesIO


def test_upload_document_requires_write_permission(client, user_factory, kb_factory):
    owner = user_factory(username="owner_doc", password="Password123!")
    visitor = user_factory(username="visitor_doc", password="Password123!")
    kb = kb_factory(owner_id=owner.id, name="文档库")

    login_response = client.post("/api/auth/login", json={"username": "visitor_doc", "password": "Password123!"})
    token = login_response.json()["access_token"]

    response = client.post(
        "/api/documents/upload",
        headers={"Authorization": f"Bearer {token}"},
        data={"kb_id": str(kb.id)},
        files={"file": ("manual.txt", BytesIO("内容".encode("utf-8")), "text/plain")},
    )

    assert response.status_code == 403


def test_upload_document_rejects_unsupported_extension(client, token_factory, kb_factory, db_session):
    token = token_factory(username="owner_ext", password="Password123!")

    from app.models import User

    user = db_session.query(User).filter_by(username="owner_ext").one()
    kb = kb_factory(owner_id=user.id, name="扩展名测试库")

    response = client.post(
        "/api/documents/upload",
        headers={"Authorization": f"Bearer {token}"},
        data={"kb_id": str(kb.id)},
        files={"file": ("archive.exe", BytesIO(b"dummy"), "application/octet-stream")},
    )

    assert response.status_code == 400
    assert "暂不支持" in response.json()["error"]["message"]


def test_upload_document_success_returns_document_record(client, token_factory, kb_factory, db_session, monkeypatch):
    token = token_factory(username="owner_upload", password="Password123!")

    from app.api.routes import documents as document_routes
    from app.models import User

    user = db_session.query(User).filter_by(username="owner_upload").one()
    kb = kb_factory(owner_id=user.id, name="上传测试库")

    monkeypatch.setattr(document_routes, "enqueue_document_processing", lambda document_id: True)

    response = client.post(
        "/api/documents/upload",
        headers={"Authorization": f"Bearer {token}"},
        data={"kb_id": str(kb.id)},
        files={"file": ("guide.txt", BytesIO("测试文档".encode("utf-8")), "text/plain")},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["kb_id"] == kb.id
    assert data["file_name"] == "guide.txt"
    assert data["status"] == "queued"
    assert data["retry_count"] == 0
    assert data["task_source"] == "celery"


def test_reparse_increments_retry_count(client, token_factory, kb_factory, db_session, monkeypatch):
    token = token_factory(username="owner_retry", password="Password123!")

    from app.api.routes import documents as document_routes
    from app.services.document_service import document_service
    from app.models import User

    user = db_session.query(User).filter_by(username="owner_retry").one()
    kb = kb_factory(owner_id=user.id, name="重试测试库")

    monkeypatch.setattr(document_service, "process_document", lambda document_id: None)
    monkeypatch.setattr(document_routes, "enqueue_document_processing", lambda document_id: False)

    upload_response = client.post(
        "/api/documents/upload",
        headers={"Authorization": f"Bearer {token}"},
        data={"kb_id": str(kb.id)},
        files={"file": ("retry.txt", BytesIO("测试文档".encode("utf-8")), "text/plain")},
    )
    document_id = upload_response.json()["id"]

    reparse_response = client.post(
        f"/api/documents/{document_id}/reparse",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert reparse_response.status_code == 200
    data = reparse_response.json()
    assert data["status"] == "queued"
    assert data["retry_count"] == 1
    assert data["task_source"] == "background"
