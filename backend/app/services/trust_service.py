from datetime import UTC
from decimal import Decimal, ROUND_HALF_UP
from sqlalchemy import select
from app.models import Engagement, WorkerProfile, EmployerProfile, Review

DIMENSIONS = {
    "worker": ("punctuality", "work_quality", "conduct", "reliability"),
    "employer": ("payment_promptness", "workplace_safety", "requirement_accuracy"),
}


def tier(p):
    if p.verification_status != "VERIFIED":
        return "UNVERIFIED"
    n, r, c = p.completed_engagements_count, p.avg_rating, p.completion_rate_pct
    if n >= 10 and r >= Decimal("4.7") and c >= 95 and not p.no_show_count:
        return "ELITE"
    if n >= 5 and r >= Decimal("4.4") and c >= 90:
        return "GOLD"
    if n >= 2 and r >= 4 and not p.no_show_count:
        return "SILVER"
    return "BRONZE"


def recalculate_trust(db, uid, role="worker"):
    db.flush()
    worker = role == "worker"
    model = WorkerProfile if worker else EmployerProfile
    column = Engagement.worker_id if worker else Engagement.employer_id
    p = db.scalar(
        select(model)
        .filter_by(user_id=uid)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if not p:
        return
    reviews = db.scalars(
        select(Review).join(Engagement).where(column == uid, Review.reviewee_id == uid)
    ).all()
    if reviews:
        p.total_reviews = len(reviews)
        p.avg_rating = (
            Decimal(sum(r.rating for r in reviews)) / len(reviews)
        ).quantize(Decimal(".01"), rounding=ROUND_HALF_UP)
    summary = {}
    for key in DIMENSIONS[role]:
        values = [
            r.behavioral_ratings_json[key]
            for r in reviews
            if key in (r.behavioral_ratings_json or {})
        ]
        if values:
            summary[key] = round(sum(values) / len(values), 2)
    p.behavioral_summary_json = summary
    if worker:
        rows = db.scalars(select(Engagement).where(column == uid)).all()
        n = p.completed_engagements_count = sum(e.status == "COMPLETED" for e in rows)
        missed = p.no_show_count = sum(e.no_show_reported_at is not None for e in rows)
        p.completion_rate_pct = round(100 * n / (n + missed), 2) if n + missed else 100
        arrivals = [e for e in rows if e.start_otp_verified_at and e.scheduled_start_at]

        def utc(dt):
            return dt if dt.tzinfo else dt.replace(tzinfo=UTC)

        timely = sum(
            utc(e.start_otp_verified_at) <= utc(e.scheduled_start_at) for e in arrivals
        )
        p.on_time_rate_pct = (
            round(100 * timely / (len(arrivals) + missed), 2)
            if arrivals or missed
            else 100
        )
        p.trust_tier = tier(p)
    db.flush()
    return p
