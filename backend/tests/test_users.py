"""用户管理接口测试。

用途：
- 验证管理员接口权限控制
- 验证用户列表与管理员状态更新行为
"""


def test_non_admin_cannot_list_users(client, token_factory):
    token = token_factory(username="normal_user", password="Password123!", is_admin=False)

    response = client.get("/api/users", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 403


def test_admin_can_list_users(client, token_factory, user_factory):
    admin_token = token_factory(username="admin_list_users", password="Password123!", is_admin=True)
    user_factory(username="list_target", password="Password123!", is_admin=False)

    response = client.get("/api/users", headers={"Authorization": f"Bearer {admin_token}"})

    assert response.status_code == 200
    usernames = {item["username"] for item in response.json()}
    assert "admin_list_users" in usernames
    assert "list_target" in usernames


def test_admin_can_update_user_admin_status(client, token_factory, user_factory):
    admin_token = token_factory(username="admin_update_users", password="Password123!", is_admin=True)
    target_user = user_factory(username="target_user", password="Password123!", is_admin=False)

    response = client.put(
        f"/api/users/{target_user.id}/admin",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"is_admin": True},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == target_user.id
    assert data["is_admin"] is True
