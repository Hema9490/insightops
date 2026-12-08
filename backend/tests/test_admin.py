from tests.conftest import auth


def test_non_admin_cannot_list_users(client, user_token):
    assert client.get("/api/admin/users", headers=auth(user_token)).status_code == 403


def test_admin_can_list_users(client, admin_token, user_token):
    resp = client.get("/api/admin/users", headers=auth(admin_token))
    assert resp.status_code == 200
    assert len(resp.get_json()) == 2


def test_admin_can_promote_user(client, admin_token, user_token):
    users = client.get("/api/admin/users", headers=auth(admin_token)).get_json()
    target = next(u for u in users if u["email"] == "user@test.com")
    resp = client.patch(
        f"/api/admin/users/{target['id']}/role", json={"role": "admin"}, headers=auth(admin_token)
    )
    assert resp.status_code == 200
    assert resp.get_json()["role"] == "admin"


def test_invalid_role_rejected(client, admin_token, user_token):
    users = client.get("/api/admin/users", headers=auth(admin_token)).get_json()
    target = next(u for u in users if u["email"] == "user@test.com")
    resp = client.patch(
        f"/api/admin/users/{target['id']}/role", json={"role": "superuser"}, headers=auth(admin_token)
    )
    assert resp.status_code == 400


def test_non_admin_cannot_seed(client, user_token):
    assert client.post("/api/admin/seed", headers=auth(user_token)).status_code == 403
