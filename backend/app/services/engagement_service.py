from datetime import UTC, datetime, timedelta

from app.services.activity_service import execution
from app.models import (
    City,
    Dispute,
    EmployerProfile,
    Engagement,
    EscrowRecord,
    Locality,
    LedgerEntry,
    Notification,
    Review,
    WorkerProfile,
)
from app.models.enums import EngagementStatus as E
from app.models.enums import EscrowStatus as S
from fastapi import HTTPException
from sqlalchemy import select


def participant(db, engagement_id, uid, lock=False):
    # All writes serialize on the engagement before reading escrow or reviews.
    stmt = select(Engagement).where(Engagement.id == engagement_id)
    e = db.scalar(stmt.with_for_update() if lock else stmt)
    if not e:
        raise HTTPException(404, "Agreement not found")
    if uid not in (e.worker_id, e.employer_id):
        raise HTTPException(403, "Participants only")
    return e


def escrow_for(db, e):
    return db.scalar(select(EscrowRecord).filter_by(engagement_id=e.id))


def notify(db, e, uid, title):
    worker = uid == e.employer_id
    role = "worker" if worker else "employer"
    db.add(
        Notification(
            user_id=e.worker_id if worker else e.employer_id,
            title=title,
            body=e.contract_terms_json["title"],
            link_path=f"/{role}/engagements",
        )
    )


def describe(db, e, uid):
    return summaries(db, [e], uid == e.worker_id)[0]


def summaries(db, rows, worker):
    # A bulk employer may have hundreds of agreements on the same screen.
    if not rows:
        return []
    ids = [e.id for e in rows]
    model = EmployerProfile if worker else WorkerProfile

    def other(e):
        return e.employer_id if worker else e.worker_id

    profiles = {
        p.user_id: p
        for p in db.scalars(
            select(model).where(model.user_id.in_({other(e) for e in rows}))
        )
    }
    escrows = {
        s.engagement_id: s
        for s in db.scalars(
            select(EscrowRecord).where(EscrowRecord.engagement_id.in_(ids))
        )
    }
    disputes = dict(
        db.execute(
            select(Dispute.engagement_id, Dispute.id).where(
                Dispute.engagement_id.in_(ids)
            )
        ).all()
    )
    payouts = dict(
        db.execute(
            select(EscrowRecord.engagement_id, LedgerEntry.amount)
            .join(LedgerEntry)
            .where(
                EscrowRecord.engagement_id.in_(ids),
                LedgerEntry.account_bucket == "WORKER_PAYOUT",
                LedgerEntry.entry_type == "CREDIT",
            )
        ).all()
    )
    feedback = {eid: [] for eid in ids}
    for r in db.scalars(
        select(Review).where(Review.engagement_id.in_(ids)).order_by(Review.id)
    ):
        feedback[r.engagement_id].append(
            dict(
                reviewer_id=r.reviewer_id,
                rating=r.rating,
                comment=r.comment,
                behavioral_ratings=r.behavioral_ratings_json,
            )
        )

    def names(cls, key):
        keys = {e.contract_terms_json.get(key) for e in rows}
        return dict(db.execute(select(cls.id, cls.name).where(cls.id.in_(keys))).all())

    cities = names(City, "city_id")
    localities = names(Locality, "locality_id")
    results = []
    for e in rows:
        terms = e.contract_terms_json
        location = [
            localities.get(terms.get("locality_id")),
            cities.get(terms.get("city_id")),
        ]
        p = profiles[other(e)]
        reviews = feedback[e.id]
        done = any(r["reviewer_id"] != other(e) for r in reviews)
        results.append(
            {
                **vars(e),
                "start_otp_code": None if worker else e.start_otp_code,
                "released_worker_amount": payouts.get(e.id, 0),
                "dispute_id": disputes.get(e.id),
                "job": dict(
                    id=e.job_id,
                    title=terms["title"],
                    location=", ".join(filter(None, location)),
                ),
                "counterpart": dict(
                    user_id=p.user_id,
                    name=p.display_name if worker else p.full_name,
                    avg_rating=p.avg_rating,
                ),
                "escrow": escrows.get(e.id),
                "reviews": reviews,
                "has_reviewed": done,
                "can_review": e.status == E.COMPLETED and not done,
            }
        )
    return results


def mine(db, uid, role):
    column = Engagement.worker_id if role == "worker" else Engagement.employer_id
    rows = db.scalars(
        select(Engagement).where(column == uid).order_by(Engagement.id.desc())
    ).all()
    return summaries(db, rows, role == "worker")


def require(condition):
    if not condition:
        raise HTTPException(409, "Invalid agreement or escrow state")


def change(db, e, uid, action, data=None):
    worker = uid == e.worker_id
    s = escrow_for(db, e)
    if action == "sign":
        field = "worker_signed_at" if worker else "employer_signed_at"
        require(e.status == E.PENDING_SIGNATURE and not getattr(e, field))
        setattr(e, field, datetime.now(UTC))
        title = "Counterpart signed your agreement"
        if e.worker_signed_at and e.employer_signed_at:
            e.status = E.ACTIVE
            title = "Both parties signed the agreement"
    elif action == "dispute":
        require(
            s
            and s.status in (S.FUNDS_HELD, S.WORK_STARTED, S.COMPLETION_REQUESTED)
            and e.status in (E.ACTIVE, E.COMPLETION_REQUESTED)
        )
        e.status, s.status = E.DISPUTED, S.DISPUTED
        db.add(
            Dispute(
                engagement_id=e.id, raised_by_id=uid, **data.model_dump(mode="json")
            )
        )
        title = "Dispute raised. Escrow release is frozen."
    elif action == "start-work":
        require(
            e.worker_signed_at
            and e.employer_signed_at
            and e.status == E.ACTIVE
            and s
            and s.status == S.FUNDS_HELD
        )
        if data:
            if not worker:
                raise HTTPException(403, "Worker only")
            if not e.start_otp_code or data.otp_code != e.start_otp_code:
                raise HTTPException(400, "Incorrect arrival PIN")
            e.start_otp_verified_at = datetime.now(UTC)
            if e.planned_days > 1:
                from app.services.execution_service import log_day

                log_day(db, e, verified=True)
        e.start_otp_code = None
        s.status = S.WORK_STARTED
        title = "Work started"
    elif action == "request-completion":
        if not worker:
            raise HTTPException(403, "Worker only")
        require(e.status == E.ACTIVE and s and s.status == S.WORK_STARTED)
        e.status, s.status = E.COMPLETION_REQUESTED, S.COMPLETION_REQUESTED
        e.completion_requested_at = datetime.now(UTC)
        e.auto_release_at = e.completion_requested_at + timedelta(hours=48)
        title = "Please confirm work completion"
    elif action == "confirm-completion":
        from app.services.escrow_service import release

        if worker:
            raise HTTPException(403, "Employer only")
        require(
            e.status == E.COMPLETION_REQUESTED
            and s
            and s.status == S.COMPLETION_REQUESTED
        )
        release(db, s)
        e.status = E.COMPLETED
        from app.services.trust_service import recalculate_trust

        recalculate_trust(db, e.worker_id)
        title = "Sandbox escrow released. Reviews unlocked."
    else:
        raise HTTPException(404)
    category, event, summary = {
        "sign": ("ENGAGEMENT", "AGREEMENT_SIGNED", "Signed the work agreement."),
        "dispute": ("DISPUTE", "DISPUTE_OPENED", "Opened a dispute and froze escrow."),
        "start-work": ("ATTENDANCE", "ARRIVAL_OTP_VERIFIED", "Verified arrival.")
        if data
        else ("ENGAGEMENT", "WORK_STARTED", "Started work."),
        "request-completion": (
            "ENGAGEMENT",
            "COMPLETION_REQUESTED",
            "Requested completion.",
        ),
        "confirm-completion": (
            "ESCROW",
            "ESCROW_RELEASED",
            "Confirmed completion and released sandbox funds.",
        ),
    }[action]
    execution(db, e, uid, category, event, summary)
    notify(db, e, uid, title)
    db.commit()
    return describe(db, e, uid)
