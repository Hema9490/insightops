from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from app.extensions import db, redis_client
from app.models import Order

orders_bp = Blueprint("orders", __name__, url_prefix="/api/orders")


def _invalidate_analytics_cache():
    for key in redis_client.scan_iter("analytics:*"):
        redis_client.delete(key)


@orders_bp.post("")
@jwt_required()
def create_order():
    identity = get_jwt_identity()
    data = request.get_json() or {}

    required = ["customer_name", "product", "quantity", "amount"]
    missing = [f for f in required if f not in data]
    if missing:
        return jsonify({"error": f"missing fields: {', '.join(missing)}"}), 400

    order = Order(
        user_id=int(identity),
        customer_name=data["customer_name"],
        product=data["product"],
        quantity=int(data["quantity"]),
        amount=float(data["amount"]),
        status=data.get("status", "pending"),
    )
    db.session.add(order)
    db.session.commit()
    _invalidate_analytics_cache()

    return jsonify(order.to_dict()), 201


@orders_bp.get("")
@jwt_required()
def list_orders():
    identity = get_jwt_identity()
    claims = get_jwt()

    page = request.args.get("page", 1, type=int)
    per_page = min(request.args.get("per_page", 20, type=int), 100)
    status = request.args.get("status")

    query = Order.query
    if claims.get("role") != "admin":
        query = query.filter_by(user_id=int(identity))
    if status:
        query = query.filter_by(status=status)

    query = query.order_by(Order.created_at.desc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        "orders": [o.to_dict() for o in pagination.items],
        "total": pagination.total,
        "page": page,
        "pages": pagination.pages,
    })


@orders_bp.get("/<int:order_id>")
@jwt_required()
def get_order(order_id):
    identity = get_jwt_identity()
    claims = get_jwt()
    order = Order.query.get_or_404(order_id)
    if claims.get("role") != "admin" and order.user_id != int(identity):
        return jsonify({"error": "forbidden"}), 403
    return jsonify(order.to_dict())


@orders_bp.put("/<int:order_id>")
@jwt_required()
def update_order(order_id):
    identity = get_jwt_identity()
    claims = get_jwt()
    order = Order.query.get_or_404(order_id)
    if claims.get("role") != "admin" and order.user_id != int(identity):
        return jsonify({"error": "forbidden"}), 403

    data = request.get_json() or {}
    for field in ["customer_name", "product", "quantity", "amount", "status"]:
        if field in data:
            setattr(order, field, data[field])

    db.session.commit()
    _invalidate_analytics_cache()
    return jsonify(order.to_dict())


@orders_bp.delete("/<int:order_id>")
@jwt_required()
def delete_order(order_id):
    claims = get_jwt()
    if claims.get("role") != "admin":
        return jsonify({"error": "admin access required"}), 403
    order = Order.query.get_or_404(order_id)
    db.session.delete(order)
    db.session.commit()
    _invalidate_analytics_cache()
    return jsonify({"message": "deleted"})
