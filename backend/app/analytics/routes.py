import json
from datetime import date, timedelta
from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required
from sqlalchemy import func
from app.extensions import db, redis_client
from app.models import Order, AnomalyFlag
from app.config import Config

analytics_bp = Blueprint("analytics", __name__, url_prefix="/api/analytics")


def _cache_get(key):
    val = redis_client.get(key)
    return json.loads(val) if val else None


def _cache_set(key, value, ttl=None):
    redis_client.setex(key, ttl or Config.CACHE_TTL_SECONDS, json.dumps(value, default=str))


@analytics_bp.get("/summary")
@jwt_required()
def summary():
    cache_key = "analytics:summary"
    cached = _cache_get(cache_key)
    if cached:
        return jsonify({**cached, "cached": True})

    total_orders = db.session.query(func.count(Order.id)).scalar() or 0
    total_revenue = db.session.query(func.coalesce(func.sum(Order.amount), 0)).scalar() or 0
    by_status = dict(
        db.session.query(Order.status, func.count(Order.id)).group_by(Order.status).all()
    )

    result = {
        "total_orders": total_orders,
        "total_revenue": round(float(total_revenue), 2),
        "by_status": by_status,
    }
    _cache_set(cache_key, result)
    return jsonify({**result, "cached": False})


@analytics_bp.get("/timeseries")
@jwt_required()
def timeseries():
    days = min(request.args.get("days", 30, type=int), 180)
    cache_key = f"analytics:timeseries:{days}"
    cached = _cache_get(cache_key)
    if cached:
        return jsonify({"data": cached, "cached": True})

    since = date.today() - timedelta(days=days)
    rows = (
        db.session.query(
            func.date(Order.created_at).label("day"),
            func.count(Order.id).label("order_count"),
            func.coalesce(func.sum(Order.amount), 0).label("revenue"),
        )
        .filter(func.date(Order.created_at) >= since)
        .group_by(func.date(Order.created_at))
        .order_by(func.date(Order.created_at))
        .all()
    )

    data = [
        {"date": str(r.day), "order_count": r.order_count, "revenue": round(float(r.revenue), 2)}
        for r in rows
    ]
    _cache_set(cache_key, data)
    return jsonify({"data": data, "cached": False})


@analytics_bp.get("/anomalies")
@jwt_required()
def anomalies():
    days = min(request.args.get("days", 30, type=int), 180)
    since = date.today() - timedelta(days=days)
    flags = (
        AnomalyFlag.query.filter(AnomalyFlag.date >= since)
        .order_by(AnomalyFlag.date.desc())
        .all()
    )
    return jsonify([f.to_dict() for f in flags])
