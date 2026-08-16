"""Stripe webhook handling.

This app is a multi-tenant demo: several app users can share one Stripe
account. To attribute an incoming Stripe event to the right app user, the
PaymentIntent must carry metadata like:

    metadata = {"owner_email": "someone@example.com"}

(set this when you create the PaymentIntent - see backend/app/seed.py for an
example). In a "real" SaaS you'd more likely use Stripe Connect and key off
the connected account id instead - metadata is the simplest thing that
demonstrates the same attribution pattern for a portfolio project.
"""

import stripe
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from ..config import get_settings
from ..database import get_db
from ..models import Payment, User
from ..ws_manager import manager

router = APIRouter(prefix="/webhooks", tags=["webhooks"])
settings = get_settings()


@router.post("/stripe")
async def stripe_webhook(request: Request, db: Session = Depends(get_db)):
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature")

    if settings.stripe_webhook_secret:
        try:
            event = stripe.Webhook.construct_event(
                payload, sig_header, settings.stripe_webhook_secret
            )
        except (ValueError, stripe.error.SignatureVerificationError):
            raise HTTPException(status_code=400, detail="Invalid Stripe signature")
    else:
        # No webhook secret configured (e.g. local dev without `stripe listen`
        # forwarding a real secret) - fall back to trusting the raw payload.
        # Never do this in production.
        import json

        event = json.loads(payload)

    event_type = event.get("type") if isinstance(event, dict) else event["type"]
    if event_type != "payment_intent.succeeded":
        return {"status": "ignored", "type": event_type}

    obj = event["data"]["object"]
    metadata = obj.get("metadata") or {}
    owner_email = metadata.get("owner_email")

    if not owner_email:
        return {"status": "ignored", "reason": "no owner_email metadata"}

    user = db.query(User).filter(User.email == owner_email).first()
    if not user:
        return {"status": "ignored", "reason": "unknown owner_email"}

    existing = db.query(Payment).filter(Payment.stripe_payment_id == obj["id"]).first()
    if existing:
        return {"status": "duplicate"}

    payment = Payment(
        user_id=user.id,
        stripe_payment_id=obj["id"],
        amount=obj["amount"] / 100,
        currency=obj.get("currency", "usd"),
        status="succeeded",
        description=obj.get("description"),
        customer_name=metadata.get("customer_name"),
        source="stripe_webhook",
    )
    db.add(payment)
    db.commit()
    db.refresh(payment)

    await manager.broadcast(
        user.id,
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

    return {"status": "processed"}
