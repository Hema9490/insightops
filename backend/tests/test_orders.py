from tests.conftest import ORDER, auth


def test_orders_require_login(client):
    assert client.get("/api/orders").status_code == 401
    assert client.post("/api/orders", json=ORDER).status_code == 401


def test_create_order_validates_fields(client, user_token):
    resp = client.post("/api/orders", json={"product": "Widget"}, headers=auth(user_token))
    assert resp.status_code == 400
    assert "missing fields" in resp.get_json()["error"]


def test_create_and_get_order(client, user_token):
    created = client.post("/api/orders", json=ORDER, headers=auth(user_token))
    assert created.status_code == 201
    order_id = created.get_json()["id"]
    resp = client.get(f"/api/orders/{order_id}", headers=auth(user_token))
    assert resp.status_code == 200
    assert resp.get_json()["customer_name"] == "Acme"


def test_user_only_sees_own_orders(client, admin_token, user_token):
    client.post("/api/orders", json=ORDER, headers=auth(admin_token))
    client.post("/api/orders", json=ORDER, headers=auth(user_token))
    user_view = client.get("/api/orders", headers=auth(user_token)).get_json()
    admin_view = client.get("/api/orders", headers=auth(admin_token)).get_json()
    assert user_view["total"] == 1
    assert admin_view["total"] == 2


def test_user_cannot_read_someone_elses_order(client, admin_token, user_token):
    order_id = client.post("/api/orders", json=ORDER, headers=auth(admin_token)).get_json()["id"]
    resp = client.get(f"/api/orders/{order_id}", headers=auth(user_token))
    assert resp.status_code == 403


def test_update_order(client, user_token):
    order_id = client.post("/api/orders", json=ORDER, headers=auth(user_token)).get_json()["id"]
    resp = client.put(f"/api/orders/{order_id}", json={"status": "completed"}, headers=auth(user_token))
    assert resp.status_code == 200
    assert resp.get_json()["status"] == "completed"


def test_only_admin_can_delete(client, admin_token, user_token):
    order_id = client.post("/api/orders", json=ORDER, headers=auth(user_token)).get_json()["id"]
    assert client.delete(f"/api/orders/{order_id}", headers=auth(user_token)).status_code == 403
    assert client.delete(f"/api/orders/{order_id}", headers=auth(admin_token)).status_code == 200
    assert client.get(f"/api/orders/{order_id}", headers=auth(admin_token)).status_code == 404


def test_pagination(client, user_token):
    for _ in range(3):
        client.post("/api/orders", json=ORDER, headers=auth(user_token))
    resp = client.get("/api/orders?per_page=2&page=1", headers=auth(user_token)).get_json()
    assert len(resp["orders"]) == 2
    assert resp["total"] == 3
    assert resp["pages"] == 2
