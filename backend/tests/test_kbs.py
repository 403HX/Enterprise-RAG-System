"""知识库接口测试。

用途：
- 验证知识库创建、查询、权限隔离
- 覆盖普通用户与管理员两个典型角色
"""


def test_create_kb_requires_login(client):
    response = client.post("/api/kbs", json={"name": "测试知识库", "description": "desc"})
    assert response.status_code == 403


def test_user_can_create_and_list_own_kb(client, token_factory):
    token = token_factory(username="owner", password="Password123!")
    headers = {"Authorization": f"Bearer {token}"}

    create_response = client.post(
        "/api/kbs",
        json={"name": "企业制度库", "description": "内部制度"},
        headers=headers,
    )
    list_response = client.get("/api/kbs", headers=headers)

    assert create_response.status_code == 200
    assert list_response.status_code == 200
    items = list_response.json()
    assert len(items) == 1
    assert items[0]["name"] == "企业制度库"


def test_user_cannot_access_other_users_kb(client, token_factory):
    owner_token = token_factory(username="owner", password="Password123!")
    visitor_token = token_factory(username="visitor", password="Password123!")

    owner_headers = {"Authorization": f"Bearer {owner_token}"}
    visitor_headers = {"Authorization": f"Bearer {visitor_token}"}

    create_response = client.post(
        "/api/kbs",
        json={"name": "私有知识库", "description": "owner only"},
        headers=owner_headers,
    )
    kb_id = create_response.json()["id"]

    get_response = client.get(f"/api/kbs/{kb_id}", headers=visitor_headers)

    assert get_response.status_code == 403


def test_admin_can_list_all_kbs(client, token_factory):
    admin_token = token_factory(username="admin_user", password="Password123!", is_admin=True)
    user1_token = token_factory(username="user1", password="Password123!")
    user2_token = token_factory(username="user2", password="Password123!")

    user1_headers = {"Authorization": f"Bearer {user1_token}"}
    user2_headers = {"Authorization": f"Bearer {user2_token}"}
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    client.post("/api/kbs", json={"name": "知识库A", "description": ""}, headers=user1_headers)
    client.post("/api/kbs", json={"name": "知识库B", "description": ""}, headers=user2_headers)

    response = client.get("/api/kbs", headers=admin_headers)

    assert response.status_code == 200
    names = {item["name"] for item in response.json()}
    assert {"知识库A", "知识库B"}.issubset(names)
