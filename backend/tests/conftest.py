import os

os.environ.setdefault("DATABASE_URL", "sqlite:///test.db")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret")

import pytest

from app import create_app
from app.extensions import db


class FakeRedis:
    """Minimal in-memory stand-in for the Redis calls the app makes."""

    def __init__(self):
        self.store = {}

    def get(self, key):
        return self.store.get(key)

    def setex(self, key, ttl, value):
        self.store[key] = value

    def delete(self, key):
        self.store.pop(key, None)

    def scan_iter(self, pattern):
        prefix = pattern.rstrip("*")
        return [k for k in list(self.store) if k.startswith(prefix)]


@pytest.fixture()
def app(monkeypatch):
    fake = FakeRedis()
    monkeypatch.setattr("app.orders.routes.redis_client", fake)
    monkeypatch.setattr("app.analytics.routes.redis_client", fake)

    app = create_app()
    app.config["TESTING"] = True
    with app.app_context():
        db.drop_all()
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def register(client, email, password="password1"):
    return client.post("/api/auth/register", json={"email": email, "password": password})


def login_token(client, email, password="password1"):
    resp = client.post("/api/auth/login", json={"email": email, "password": password})
    return resp.get_json()["access_token"]


def auth(token):
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def admin_token(client):
    register(client, "admin@test.com")  # first user becomes admin
    return login_token(client, "admin@test.com")


@pytest.fixture()
def user_token(client, admin_token):
    register(client, "user@test.com")  # second user is a normal user
    return login_token(client, "user@test.com")


ORDER = {"customer_name": "Acme", "product": "Widget", "quantity": 2, "amount": 49.5}
