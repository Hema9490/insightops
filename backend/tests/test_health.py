import os
os.environ.setdefault("DATABASE_URL", "sqlite:///test.db")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")

from app import create_app
from app.extensions import db


def make_app():
    app = create_app()
    app.config["TESTING"] = True
    return app


def test_health_check():
    app = make_app()
    with app.app_context():
        db.create_all()
    client = app.test_client()
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.get_json()["status"] == "ok"


def test_register_and_login():
    app = make_app()
    with app.app_context():
        db.drop_all()
        db.create_all()
    client = app.test_client()

    resp = client.post("/api/auth/register", json={"email": "a@a.com", "password": "password1"})
    assert resp.status_code == 201

    resp = client.post("/api/auth/login", json={"email": "a@a.com", "password": "password1"})
    assert resp.status_code == 200
    assert "access_token" in resp.get_json()
