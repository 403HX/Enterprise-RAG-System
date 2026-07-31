"""系统设置接口测试。
用途：
- 验证只有管理员可以访问系统设置
- 验证检索、Prompt、模型配置的增删改查
"""


def test_non_admin_cannot_access_settings(client, token_factory):
    token = token_factory(username="normal_settings_user", password="Password123!", is_admin=False)

    response = client.get("/api/settings", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 403


def test_admin_can_get_and_update_settings(client, token_factory):
    token = token_factory(username="admin_settings", password="Password123!", is_admin=True)
    headers = {"Authorization": f"Bearer {token}"}

    get_response = client.get("/api/settings", headers=headers)
    update_retrieval = client.put(
        "/api/settings/retrieval",
        headers=headers,
        json={
            "top_k": 8,
            "chunk_size": 600,
            "chunk_overlap": 120,
            "use_reranker": True,
            "rerank_candidate_count": 15,
            "use_retrieval_cache": True,
            "retrieval_cache_ttl_seconds": 1200,
            "use_answer_cache": True,
            "answer_cache_ttl_seconds": 2400,
            "use_rate_limit": True,
            "login_rate_limit": 12,
            "login_rate_limit_window_seconds": 90,
            "chat_rate_limit": 24,
            "chat_rate_limit_window_seconds": 120,
        },
    )
    update_prompt = client.put(
        "/api/settings/prompt",
        headers=headers,
        json={"system_prompt": "你是企业知识助手", "summary_trigger_messages": 10, "summary_keep_recent": 4},
    )
    refreshed = client.get("/api/settings", headers=headers)

    assert get_response.status_code == 200
    assert update_retrieval.status_code == 200
    assert update_prompt.status_code == 200
    assert refreshed.status_code == 200
    data = refreshed.json()
    assert data["retrieval"]["top_k"] == 8
    assert data["retrieval"]["chunk_size"] == 600
    assert data["retrieval"]["use_reranker"] is True
    assert data["retrieval"]["rerank_candidate_count"] == 15
    assert data["retrieval"]["use_retrieval_cache"] is True
    assert data["retrieval"]["retrieval_cache_ttl_seconds"] == 1200
    assert data["retrieval"]["use_answer_cache"] is True
    assert data["retrieval"]["answer_cache_ttl_seconds"] == 2400
    assert data["retrieval"]["use_rate_limit"] is True
    assert data["retrieval"]["login_rate_limit"] == 12
    assert data["retrieval"]["login_rate_limit_window_seconds"] == 90
    assert data["retrieval"]["chat_rate_limit"] == 24
    assert data["retrieval"]["chat_rate_limit_window_seconds"] == 120
    assert data["prompt"]["system_prompt"] == "你是企业知识助手"
    assert data["prompt"]["summary_trigger_messages"] == 10


def test_admin_can_create_update_and_delete_model_config(client, token_factory):
    token = token_factory(username="admin_models", password="Password123!", is_admin=True)
    headers = {"Authorization": f"Bearer {token}"}

    create_response = client.post(
        "/api/settings/models",
        headers=headers,
        json={
            "model_type": "chat",
            "provider": "deepseek",
            "model_name": "deepseek-chat",
            "base_url": "https://api.deepseek.com/v1",
            "api_key": "masked-key",
            "is_active": True,
            "is_default": True,
            "extra_config": None,
        },
    )

    assert create_response.status_code == 200
    model_id = create_response.json()["id"]

    update_response = client.put(
        f"/api/settings/models/{model_id}",
        headers=headers,
        json={
            "provider": "deepseek",
            "model_name": "deepseek-chat-v2",
            "is_default": True,
        },
    )
    list_response = client.get("/api/settings/models", headers=headers)
    delete_response = client.delete(f"/api/settings/models/{model_id}", headers=headers)

    assert update_response.status_code == 200
    assert update_response.json()["model_name"] == "deepseek-chat-v2"
    assert list_response.status_code == 200
    assert any(item["id"] == model_id for item in list_response.json())
    assert delete_response.status_code == 200
