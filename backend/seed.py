"""Seed sample data for local testing:  python seed.py"""
import random
from datetime import datetime, timedelta
from app import create_app
from app.extensions import db
from app.models import User, Order

app = create_app()

PRODUCTS = ["Widget A", "Widget B", "Gadget Pro", "Service Plan", "Bulk Pack"]
STATUSES = ["pending", "completed", "cancelled"]

with app.app_context():
    db.create_all()

    admin = User.query.filter_by(email="admin@insightops.com").first()
    if not admin:
        admin = User(email="admin@insightops.com", role="admin")
        admin.set_password("admin123")
        db.session.add(admin)
        db.session.commit()
        print("Created admin@insightops.com / admin123")

    if Order.query.count() == 0:
        for day_offset in range(45):
            day = datetime.utcnow() - timedelta(days=day_offset)
            # Inject a couple of artificial spikes for the anomaly demo
            n_orders = random.randint(3, 8)
            if day_offset in (5, 20):
                n_orders += 25
            for _ in range(n_orders):
                order = Order(
                    user_id=admin.id,
                    customer_name=random.choice(["Acme Co", "Globex", "Initech", "Umbrella"]),
                    product=random.choice(PRODUCTS),
                    quantity=random.randint(1, 10),
                    amount=round(random.uniform(20, 500), 2),
                    status=random.choice(STATUSES),
                    created_at=day,
                )
                db.session.add(order)
        db.session.commit()
        print("Seeded 45 days of sample orders (with anomaly spikes on day -5 and -20)")

    print("Seed complete.")
