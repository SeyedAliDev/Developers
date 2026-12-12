def register_user(client):
    return client.post(
        "/api/v1/auth/register",
        json={"email": "buyer@example.com", "password": "StrongPassword123"},
    )


def test_register_and_login(client):
    response = register_user(client)
    assert response.status_code == 201
    assert "password_hash" not in response.json["user"]

    login = client.post(
        "/api/v1/auth/login",
        json={"identifier": "BUYER@example.com", "password": "StrongPassword123"},
    )
    assert login.status_code == 200
    assert login.json["access_token"]
    assert login.json["refresh_token"]


def test_login_rejects_wrong_password(client):
    register_user(client)
    response = client.post(
        "/api/v1/auth/login",
        json={"identifier": "buyer@example.com", "password": "wrong-password"},
    )
    assert response.status_code == 401
    assert response.json["error"]["code"] == "invalid_credentials"


def test_me_requires_access_token(client):
    register_user(client)
    login = client.post(
        "/api/v1/auth/login",
        json={"identifier": "buyer@example.com", "password": "StrongPassword123"},
    )
    token = login.json["access_token"]
    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert response.json["user"]["email"] == "buyer@example.com"


def test_refresh_rotates_refresh_token(client):
    register_user(client)
    login = client.post(
        "/api/v1/auth/login",
        json={"identifier": "buyer@example.com", "password": "StrongPassword123"},
    )
    old_refresh = login.json["refresh_token"]
    refreshed = client.post(
        "/api/v1/auth/refresh",
        headers={"Authorization": f"Bearer {old_refresh}"},
    )
    assert refreshed.status_code == 200
    assert refreshed.json["refresh_token"] != old_refresh

    reuse = client.post(
        "/api/v1/auth/refresh",
        headers={"Authorization": f"Bearer {old_refresh}"},
    )
    assert reuse.status_code == 401


def test_logout_revokes_access_and_refresh_tokens(client):
    register_user(client)
    login = client.post(
        "/api/v1/auth/login",
        json={"identifier": "buyer@example.com", "password": "StrongPassword123"},
    )
    access = login.json["access_token"]
    refresh = login.json["refresh_token"]
    logout = client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {access}"},
        json={"refresh_token": refresh},
    )
    assert logout.status_code == 200

    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {access}"})
    assert me.status_code == 401
    refresh_again = client.post(
        "/api/v1/auth/refresh",
        headers={"Authorization": f"Bearer {refresh}"},
    )
    assert refresh_again.status_code == 401
