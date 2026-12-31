from decimal import ROUND_HALF_UP, Decimal

from app.models import EmployerProfile, Engagement, Review, WorkerProfile
from app.services.engagement_service import notify, require
from fastapi import HTTPException
from sqlalchemy import func, select


def profile(db, uid, role, lock=False):
    model = WorkerProfile if role == "worker" else EmployerProfile
    stmt = select(model).filter_by(user_id=uid)
    p = db.scalar(stmt.with_for_update() if lock else stmt)
    if not p:
        raise HTTPException(404, "Profile not found")
    return p


def received(uid, role):
    participant = Engagement.worker_id if role == "worker" else Engagement.employer_id
    return (
        select(Review)
        .join(Engagement)
        .where(Review.reviewee_id == uid, participant == uid)
    )


def submit(db, e, uid, data):
    require(e.status == "COMPLETED")
    if db.scalar(select(Review.id).filter_by(engagement_id=e.id, reviewer_id=uid)):
        raise HTTPException(409, "Already reviewed")
    target, role = (
        (e.worker_id, "worker") if uid == e.employer_id else (e.employer_id, "employer")
    )
    p = profile(db, target, role, lock=True)
    r = Review(
        engagement_id=e.id, reviewer_id=uid, reviewee_id=target, **data.model_dump()
    )
    db.add(r)
    db.flush()
    total, count = db.execute(
        received(target, role).with_only_columns(
            func.sum(Review.rating), func.count(Review.id)
        )
    ).one()
    p.avg_rating = (Decimal(total) / count).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    p.total_reviews = count
    notify(db, e, uid, "New review")
    db.commit()
    return r
