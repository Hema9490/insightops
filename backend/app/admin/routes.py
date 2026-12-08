import random
from datetime import datetime, timedelta
from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy import func
from app.extensions import db, redis_client
from app.models import User, Order, AnomalyFlag
from app.ml.anomaly import detect_anomalies
from app.utils.decorators import admin_required

admin_bp = Blueprint("admin", __name__, url_prefix="/api/admin")


@admin_bp.get("/users")
@jwt_required()
@admin_required()
def list_users():
    users = User.query.order_by(User.created_at.desc()).all()
    return jsonify([u.to_dict() for u in users])


@admin_bp.patch("/users/<int:user_id>/role")
@jwt_required()
@admin_required()
def update_role(user_id):
    data = request.get_json() or {}
    role = data.get("role")
    if role not in ("user", "admin"):
        return jsonify({"error": "role must be 'user' or 'admin'"}), 400

    user = User.query.get_or_404(user_id)
    user.role = role
    db.session.commit()
    return jsonify(user.to_dict())


@admin_bp.post("/seed")
@jwt_required()
@admin_required()
def seed_demo_data():
    """Load 45 days of demo orders and run anomaly detection once.
    Use ?reset=1 to clear existing orders and alerts first."""
    reset = request.args.get("reset") == "1"
    if Order.query.count() > 0 and not reset:
        return jsonify({"error": "orders already exist"}), 409

    if reset:
        AnomalyFlag.query.delete()
        Order.query.delete()
        db.session.commit()

    user_id = int(get_jwt_identity())
    products = ["Widget A", "Widget B", "Gadget Pro", "Service Plan", "Bulk Pack"]
    statuses = ["pending", "completed", "cancelled"]
    customers = ["Acme Co", "Globex", "Initech", "Umbrella"]

    count = 0
    for day_offset in range(45):
        day = datetime.utcnow() - timedelta(days=day_offset)
        n_orders = random.randint(3, 8)
        if day_offset in (5, 20):
            n_orders += 25  # artificial spikes for the demo
        for _ in range(n_orders):
            db.session.add(Order(
                user_id=user_id,
                customer_name=random.choice(customers),
                product=random.choice(products),
                quantity=random.randint(1, 10),
                amount=round(random.uniform(20, 500), 2),
                status=random.choice(statuses),
                created_at=day,
            ))
            count += 1
    db.session.commit()

    rows = (
        db.session.query(func.date(Order.created_at), func.count(Order.id))
        .group_by(func.date(Order.created_at))
        .order_by(func.date(Order.created_at))
        .all()
    )
    dates = [r[0] for r in rows]
    values = [float(r[1]) for r in rows]
    flagged = 0
    for r in detect_anomalies(values, dates):
        if r["is_anomaly"]:
            db.session.add(AnomalyFlag(
                date=r["date"], metric="order_count", value=r["value"],
                expected_low=r["expected_low"], expected_high=r["expected_high"],
            ))
            flagged += 1
    db.session.commit()

    for key in redis_client.scan_iter("analytics:*"):
        redis_client.delete(key)

    return jsonify({"message": "seeded", "orders": count, "anomalies": flagged}), 201
