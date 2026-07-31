"""认证接口测试。
用途：
- 验证注册、登录、当前用户三条认证主链路
- 验证登录限流返回 429
"""


def test_register_success(client):
    response = client.post(
        "/api/auth/register",
        json={
            "username": "alice",
            "email": "alice@example.com",
            "password": "Password123!",
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["username"] == "alice"
    assert data["email"] == "alice@example.com"
    assert data["is_admin"] is False


def test_register_duplicate_username_returns_400(client):
    payload = {
        "username": "alice",
        "email": "alice@example.com",
        "password": "Password123!",
    }

    first = client.post("/api/auth/register", json=payload)
    second = client.post("/api/auth/register", json=payload)

    assert first.status_code == 200
    assert second.status_code == 400


def test_login_success_returns_token_and_user(client, user_factory):
    user_factory(username="bob", password="Password123!")

    response = client.post(
        "/api/auth/login",
        json={
            "username": "bob",
            "password": "Password123!",
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["access_token"]
    assert data["token_type"] == "bearer"
    assert data["user"]["username"] == "bob"


def test_login_wrong_password_returns_401(client, user_factory):
    user_factory(username="bob", password="Password123!")

    response = client.post(
        "/api/auth/login",
        json={
            "username": "bob",
            "password": "WrongPassword!",
        },
    )

    assert response.status_code == 401


def test_me_requires_valid_token(client, token_factory):
    token = token_factory(username="charlie", password="Password123!")

    response = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["username"] == "charlie"


def test_login_rate_limited_returns_429(client, monkeypatch):
    from app.api.routes import auth as auth_routes

    def raise_limited(request, db):
        raise auth_routes.HTTPException(status_code=429, detail="登录请求过于频繁，请稍后再试")

    monkeypatch.setattr(auth_routes, "enforce_login_rate_limit", raise_limited)

    response = client.post(
        "/api/auth/login",
        json={
            "username": "bob",
            "password": "Password123!",
        },
    )

    assert response.status_code == 429
