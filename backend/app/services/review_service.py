from app.services.activity_service import track
from app.models import EmployerProfile, Engagement, Review, WorkerProfile
from app.services.engagement_service import notify, require
from fastapi import HTTPException
from sqlalchemy import select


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
    from app.services.trust_service import DIMENSIONS, recalculate_trust

    if set(data.behavioral_ratings or {}) - set(DIMENSIONS[role]):
        raise HTTPException(422, "Invalid rating dimension for this role")
    r = Review(
        engagement_id=e.id,
        reviewer_id=uid,
        reviewee_id=target,
        rating=data.rating,
        comment=data.comment,
        behavioral_ratings_json=data.behavioral_ratings,
    )
    db.add(r)
    recalculate_trust(db, target, role)
    notify(db, e, uid, "New review")
    db.flush()
    track(
        db,
        uid,
        "WORKER" if uid == e.worker_id else "EMPLOYER",
        "REVIEW",
        "REVIEW_SUBMITTED",
        "review",
        r.id,
        "Submitted a review.",
        rating=r.rating,
    )
    db.commit()
    return r
