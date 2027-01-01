from datetime import UTC, datetime
from sqlalchemy import select, update
from app.models import Engagement, Job, Dispute
from app.services.application_service import release_engagement_seat
from app.services.engagement_service import escrow_for, notify
from app.services.escrow_service import release
from app.services.trust_service import recalculate_trust


def run_lifecycle_sweeps(db, now=None):
    """Caller commits together with the audit record."""
    now = now or datetime.now(UTC)
    db.flush()
    expired = db.execute(
        update(Job)
        .where(Job.status == "OPEN", Job.start_date < now.date())
        .values(status="EXPIRED")
    ).rowcount
    timed = paid = 0

    def due(state, field):
        return db.scalars(
            select(Engagement)
            .where(
                Engagement.status == state,
                field <= now,
                Engagement.safety_flagged.is_(False),
            )
            .order_by(Engagement.id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )

    for e in due("PENDING_SIGNATURE", Engagement.signature_expires_at):
        e.status = "CANCELLED"
        e.cancellation_policy_applied = "SIGNATURE_TIMEOUT"
        release_engagement_seat(db, e.job_id)
        notify(db, e, e.worker_id, "Signature deadline expired")
        timed += 1
    for e in due("COMPLETION_REQUESTED", Engagement.auto_release_at):
        s = escrow_for(db, e)
        if (
            not s
            or s.status != "COMPLETION_REQUESTED"
            or db.scalar(select(Dispute.id).filter_by(engagement_id=e.id))
        ):
            continue
        release(db, s)
        e.status = "COMPLETED"
        recalculate_trust(db, e.worker_id)
        for uid in (e.worker_id, e.employer_id):
            notify(db, e, uid, "Sandbox escrow automatically released")
        paid += 1
    db.flush()
    return dict(
        expired_jobs=expired, timed_out_offers=timed, auto_released_engagements=paid
    )
