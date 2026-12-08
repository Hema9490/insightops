from datetime import date, timedelta

from app.ml.anomaly import detect_anomalies
from tests.conftest import ORDER, auth


def _dates(n):
    start = date(2026, 1, 1)
    return [start + timedelta(days=i) for i in range(n)]


def test_detector_needs_enough_data():
    assert detect_anomalies([5, 6, 7], _dates(3)) == []


def test_detector_flags_injected_spike():
    values = [5, 6, 5, 7, 6, 5, 6, 7, 5, 6, 6, 5, 40, 6, 5]
    results = detect_anomalies(values, _dates(len(values)))
    flagged = [r["value"] for r in results if r["is_anomaly"]]
    assert 40 in flagged


def test_summary_counts_orders(client, user_token):
    client.post("/api/orders", json=ORDER, headers=auth(user_token))
    client.post("/api/orders", json=ORDER, headers=auth(user_token))
    data = client.get("/api/analytics/summary", headers=auth(user_token)).get_json()
    assert data["total_orders"] == 2
    assert data["total_revenue"] == 99.0


def test_summary_is_cached_then_invalidated(client, user_token):
    client.post("/api/orders", json=ORDER, headers=auth(user_token))
    first = client.get("/api/analytics/summary", headers=auth(user_token)).get_json()
    second = client.get("/api/analytics/summary", headers=auth(user_token)).get_json()
    assert first["cached"] is False
    assert second["cached"] is True
    client.post("/api/orders", json=ORDER, headers=auth(user_token))
    third = client.get("/api/analytics/summary", headers=auth(user_token)).get_json()
    assert third["cached"] is False
    assert third["total_orders"] == 2


def test_analytics_requires_login(client):
    assert client.get("/api/analytics/summary").status_code == 401
    assert client.get("/api/analytics/anomalies").status_code == 401
