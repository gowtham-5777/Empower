from datetime import UTC, datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from fastapi import HTTPException
from sqlalchemy import select
from app.services.activity_service import execution
from app.models import AttendanceLog, Dispute, Job, Notification, User
from app.models.enums import AccountBucket as B
from app.services.application_service import local_date, release_engagement_seat
from app.services.engagement_service import describe, escrow_for, notify, require
from app.services.escrow_service import post_entries


def employer(e, uid):
    if uid != e.employer_id:
        raise HTTPException(403, "Employer only")


def paise(value):
    return value.quantize(Decimal(".01"), rounding=ROUND_HALF_UP)


def preview(db, e, uid, action):
    employer(e, uid)
    s = escrow_for(db, e)
    fee = worker = Decimal("0.00")
    if action == "pro-rata-settle":
        require(
            s
            and s.status in ("WORK_STARTED", "COMPLETION_REQUESTED")
            and e.status in ("ACTIVE", "COMPLETION_REQUESTED")
            and 0 < e.verified_days < e.planned_days
        )
        held = s.gross_amount
        earned = paise(held * e.verified_days / e.planned_days)
        fee = paise(earned * e.platform_fee_pct / 100)
        worker = earned - fee
        policy = "PRO_RATA_SETTLEMENT"
    else:
        require(
            e.status in ("PENDING_SIGNATURE", "ACTIVE")
            and not e.start_otp_verified_at
            and (not s or s.status in ("INITIATED", "FUNDS_HELD"))
        )
        held = s.gross_amount if s and s.status == "FUNDS_HELD" else Decimal("0.00")
        start = e.scheduled_start_at
        if start and not start.tzinfo:
            start = start.replace(tzinfo=UTC)
        policy = "STANDARD_FULL_REFUND"
        if action == "report-no-show":
            require(held and e.status == "ACTIVE")
            policy = "NO_SHOW_REFUND"
        elif held and start and start < datetime.now(UTC) + timedelta(hours=24):
            policy = "LATE_CANCEL_COMPENSATION"
            worker = paise(
                min(held * Decimal(".15") / e.planned_days, held * Decimal(".20"))
            )
    return dict(
        policy=policy,
        worker_payout=worker,
        platform_fee=fee,
        employer_refund=held - worker - fee,
    )


def settle(db, e, uid, action, expected=None, expected_days=None):
    from app.services.trust_service import recalculate_trust

    split = preview(db, e, uid, action)
    policy = split["policy"]
    if expected_days is not None and expected_days != e.verified_days:
        raise HTTPException(409, "Attendance changed. Refresh the preview.")
    if expected and expected != policy:
        raise HTTPException(409, "Policy changed. Open the preview again.")
    s = escrow_for(db, e)
    partial = action == "pro-rata-settle"
    if s and s.status != "INITIATED":
        post_entries(
            db,
            s,
            policy,
            B.ESCROW_HOLD,
            {
                B.WORKER_PAYOUT: split["worker_payout"],
                B.PLATFORM_FEE: split["platform_fee"],
                B.EMPLOYER_SANDBOX: split["employer_refund"],
            },
        )
        s.status = (
            "PARTIALLY_SETTLED" if partial or split["worker_payout"] else "REFUNDED"
        )
    e.status = "COMPLETED" if partial else "CANCELLED"
    e.start_otp_code = None
    e.cancellation_policy_applied = policy
    if action == "report-no-show":
        e.no_show_reported_at = datetime.now(UTC)
    if not partial or db.get(Job, e.job_id).is_bulk_campaign:
        release_engagement_seat(db, e.job_id)
    if partial or e.no_show_reported_at:
        recalculate_trust(db, e.worker_id)
    title = policy.replace("_", " ").capitalize()
    notify(db, e, uid, title)
    if partial:
        notify(db, e, e.worker_id, title)
    event = {
        "report-no-show": "NO_SHOW_REPORTED",
        "pro-rata-settle": "PRO_RATA_SETTLED",
    }.get(action, "ENGAGEMENT_CANCELLED")
    execution(
        db,
        e,
        uid,
        "ESCROW" if partial else "ENGAGEMENT",
        event,
        title + ".",
        policy=policy,
    )
    db.commit()
    return describe(db, e, uid)


def attendance(db, e):
    logs = db.scalars(
        select(AttendanceLog)
        .filter_by(engagement_id=e.id)
        .order_by(AttendanceLog.work_date)
    ).all()
    return dict(logs=logs, verified_days=e.verified_days, planned_days=e.planned_days)


def log_day(db, e, data=None, verified=False):
    now = datetime.now(UTC)
    day = (data and data.work_date) or local_date(now)
    if db.scalar(select(AttendanceLog.id).filter_by(engagement_id=e.id, work_date=day)):
        raise HTTPException(409, "Attendance already logged for this date")
    row = AttendanceLog(
        engagement_id=e.id,
        work_date=day,
        checked_in_at=now,
        checked_in_by_id=e.worker_id,
        notes=data and data.notes,
        status="VERIFIED" if verified else "LOGGED",
        verified_by_employer_at=now if verified else None,
    )
    db.add(row)
    if verified:
        e.verified_days = 1
    return row


def check_in(db, e, uid, data):
    if uid != e.worker_id:
        raise HTTPException(403, "Worker only")
    s = escrow_for(db, e)
    require(s and s.status == "WORK_STARTED")
    row = log_day(db, e, data)
    execution(db, e, uid, "ATTENDANCE", "ATTENDANCE_LOGGED", "Checked in for work.")
    db.commit()
    return row


def verify_day(db, e, uid, key):
    employer(e, uid)
    s = escrow_for(db, e)
    require(s and s.status in ("WORK_STARTED", "COMPLETION_REQUESTED"))
    row = db.get(AttendanceLog, key)
    if not row or row.engagement_id != e.id:
        raise HTTPException(404, "Attendance not found")
    require(row.status == "LOGGED" and e.verified_days < e.planned_days)
    row.status = "VERIFIED"
    row.verified_by_employer_at = datetime.now(UTC)
    e.verified_days += 1
    execution(
        db,
        e,
        uid,
        "ATTENDANCE",
        "ATTENDANCE_VERIFIED",
        "Verified daily attendance.",
        log_id=key,
    )
    db.commit()
    return row


def safety(db, e, uid, data):
    require(e.status in ("ACTIVE", "COMPLETION_REQUESTED"))
    s = escrow_for(db, e)
    e.safety_flagged = True
    e.start_otp_code = None
    e.status = "DISPUTED"
    if s and s.status != "INITIATED":
        s.status = "DISPUTED"
    db.add(
        Dispute(
            engagement_id=e.id,
            raised_by_id=uid,
            reason_category="Safety",
            description=data.description,
            priority="URGENT_SAFETY",
            is_safety_incident=True,
        )
    )
    notify(db, e, uid, "Urgent safety report. Agreement frozen.")
    for admin in db.scalars(select(User.id).filter_by(is_admin=True)):
        db.add(
            Notification(
                user_id=admin,
                title="Urgent safety report",
                body=e.contract_terms_json["title"],
                link_path="/admin/disputes",
            )
        )
    execution(
        db,
        e,
        uid,
        "SAFETY",
        "SAFETY_REPORT_FIRED",
        "Reported an urgent safety concern.",
    )
    db.commit()
    return describe(db, e, uid)
