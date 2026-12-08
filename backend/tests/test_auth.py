from tests.conftest import register, login_token, auth


def test_first_user_is_admin_second_is_user(client):
    first = register(client, "a@test.com").get_json()["user"]
    second = register(client, "b@test.com").get_json()["user"]
    assert first["role"] == "admin"
    assert second["role"] == "user"


def test_duplicate_email_rejected(client):
    register(client, "a@test.com")
    resp = register(client, "a@test.com")
    assert resp.status_code == 409


def test_short_password_rejected(client):
    resp = register(client, "a@test.com", password="123")
    assert resp.status_code == 400


def test_missing_fields_rejected(client):
    resp = client.post("/api/auth/register", json={})
    assert resp.status_code == 400


def test_login_wrong_password(client):
    register(client, "a@test.com")
    resp = client.post("/api/auth/login", json={"email": "a@test.com", "password": "wrong-pass"})
    assert resp.status_code == 401


def test_me_requires_token(client):
    assert client.get("/api/auth/me").status_code == 401


def test_me_returns_current_user(client):
    register(client, "a@test.com")
    token = login_token(client, "a@test.com")
    resp = client.get("/api/auth/me", headers=auth(token))
    assert resp.status_code == 200
    assert resp.get_json()["email"] == "a@test.com"


def test_refresh_token_gives_new_access_token(client):
    register(client, "a@test.com")
    data = client.post("/api/auth/login", json={"email": "a@test.com", "password": "password1"}).get_json()
    resp = client.post("/api/auth/refresh", headers=auth(data["refresh_token"]))
    assert resp.status_code == 200
    assert "access_token" in resp.get_json()
