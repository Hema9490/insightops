from datetime import date, timedelta
from sqlalchemy import func
from app.celery_app import celery
from app.extensions import db, redis_client
from app.models import Order, AnomalyFlag
from app.ml.anomaly import detect_anomalies
from app.utils.email import send_email
from app.config import Config


@celery.task(name="app.tasks.generate_daily_report")
def generate_daily_report():
    """Runs daily via Celery beat: aggregates order metrics, runs anomaly
    detection over the last 30 days, stores new flags, and emails a summary."""
    since = date.today() - timedelta(days=30)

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

    dates = [r.day for r in rows]
    counts = [r.order_count for r in rows]
    revenues = [float(r.revenue) for r in rows]

    new_flags = []
    for metric_name, values in (("order_count", counts), ("revenue", revenues)):
        results = detect_anomalies(values, dates)
        for r in results:
            if r["is_anomaly"]:
                exists = AnomalyFlag.query.filter_by(date=r["date"], metric=metric_name).first()
                if not exists:
                    flag = AnomalyFlag(
                        date=r["date"],
                        metric=metric_name,
                        value=r["value"],
                        expected_low=r["expected_low"],
                        expected_high=r["expected_high"],
                    )
                    db.session.add(flag)
                    new_flags.append(flag)
    db.session.commit()

    total_orders = sum(counts)
    total_revenue = sum(revenues)

    body_lines = [
        f"InsightOps Daily Report — {date.today().isoformat()}",
        "",
        f"Orders (last 30 days): {total_orders}",
        f"Revenue (last 30 days): {total_revenue:.2f}",
        "",
    ]
    if new_flags:
        body_lines.append("New anomalies detected:")
        for f in new_flags:
            body_lines.append(f"  - {f.date} | {f.metric} = {f.value} (expected {f.expected_low}-{f.expected_high})")
    else:
        body_lines.append("No new anomalies detected.")

    send_email(
        subject="InsightOps Daily Report",
        body="\n".join(body_lines),
        recipients=Config.REPORT_RECIPIENTS,
    )

    # Clear analytics cache so the dashboard reflects any newly flagged anomalies.
    for key in redis_client.scan_iter("analytics:*"):
        redis_client.delete(key)

    return {"orders": total_orders, "revenue": total_revenue, "new_anomalies": len(new_flags)}
