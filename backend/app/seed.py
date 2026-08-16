"""Seed a demo user + realistic fake payments so the app can be run and
demoed with zero external setup.

    cd backend
    python -m app.seed

Demo login: demo@example.com / demo1234
"""

import random
from datetime import datetime, timedelta, timezone

from .auth import hash_password
from .database import Base, SessionLocal, engine
from .models import Payment, User

DEMO_EMAIL = "demo@example.com"
DEMO_PASSWORD = "demo1234"

_CUSTOMERS = ["Acme Corp", "Blue Fin LLC", "Carter Design", "Dunlop Repair", "Nimbus Analytics"]
_STATUSES = ["succeeded"] * 9 + ["failed"]


def run():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == DEMO_EMAIL).first()
        if not user:
            user = User(email=DEMO_EMAIL, hashed_password=hash_password(DEMO_PASSWORD))
            db.add(user)
            db.commit()
            db.refresh(user)
            print(f"Created demo user: {DEMO_EMAIL} / {DEMO_PASSWORD}")
        else:
            print(f"Demo user already exists: {DEMO_EMAIL}")

        existing_count = db.query(Payment).filter(Payment.user_id == user.id).count()
        if existing_count > 0:
            print(f"{existing_count} payments already seeded for this user, skipping.")
            return

        now = datetime.now(timezone.utc)
        for i in range(30):
            amount = round(random.uniform(15, 480), 2)
            customer = random.choice(_CUSTOMERS)
            created = now - timedelta(hours=random.randint(0, 24 * 14), minutes=random.randint(0, 59))
            payment = Payment(
                user_id=user.id,
                amount=amount,
                currency="usd",
                status=random.choice(_STATUSES),
                description=f"Invoice #{1000 + i} - {customer}",
                customer_name=customer,
                source="seed",
                created_at=created,
            )
            db.add(payment)
        db.commit()
        print("Seeded 30 demo payments.")
    finally:
        db.close()


if __name__ == "__main__":
    run()
