from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from .. import schemas
from ..auth import get_current_user
from ..database import get_db
from ..models import Payment, User

router = APIRouter(prefix="/payments", tags=["payments"])


@router.get("", response_model=list[schemas.PaymentOut])
def list_payments(
    limit: int = 100,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    limit = max(1, min(limit, 500))
    return (
        db.query(Payment)
        .filter(Payment.user_id == current_user.id)
        .order_by(Payment.created_at.desc())
        .limit(limit)
        .all()
    )


@router.get("/stats", response_model=schemas.StatsOut)
def stats(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = (
        db.query(
            func.coalesce(func.sum(Payment.amount), 0.0),
            func.count(Payment.id),
        )
        .filter(Payment.user_id == current_user.id, Payment.status == "succeeded")
        .first()
    )
    gross_volume, count = row
    avg = (gross_volume / count) if count else 0.0

    total_records = db.query(func.count(Payment.id)).filter(Payment.user_id == current_user.id).scalar()

    return schemas.StatsOut(
        gross_volume=round(gross_volume, 2),
        transaction_count=count,
        average_payment=round(avg, 2),
        record_count=total_records,
    )
