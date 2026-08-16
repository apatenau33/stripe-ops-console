"""Demo-only endpoint so the real-time dashboard can be shown off without a
live Stripe account: clicking "Simulate Payment" in the UI hits this route,
which writes a fake payment and pushes it over the same WebSocket channel a
real Stripe webhook would use. This keeps the webhook code path identical
between "real" and "demo" events (both end in the same broadcast).
"""

import random

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import schemas
from ..auth import get_current_user
from ..database import get_db
from ..models import Payment, User
from ..ws_manager import manager

router = APIRouter(prefix="/demo", tags=["demo"])

_CUSTOMERS = ["Acme Corp", "Blue Fin LLC", "Carter Design", "Dunlop Repair", "Nimbus Analytics"]


@router.post("/simulate-payment", response_model=schemas.PaymentOut)
async def simulate_payment(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    amount = round(random.uniform(15, 450), 2)
    customer = random.choice(_CUSTOMERS)

    payment = Payment(
        user_id=current_user.id,
        amount=amount,
        currency="usd",
        status="succeeded",
        description=f"Invoice #{random.randint(2000, 2999)} - {customer}",
        customer_name=customer,
        source="demo",
    )
    db.add(payment)
    db.commit()
    db.refresh(payment)

    await manager.broadcast(
        current_user.id,
        {
            "type": "payment.created",
            "payment": {
                "id": payment.id,
                "amount": payment.amount,
                "currency": payment.currency,
                "status": payment.status,
                "description": payment.description,
                "customer_name": payment.customer_name,
                "source": payment.source,
                "created_at": payment.created_at.isoformat(),
            },
        },
    )

    return payment
