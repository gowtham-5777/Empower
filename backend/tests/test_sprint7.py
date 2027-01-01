from datetime import datetime, UTC, timedelta
from decimal import Decimal
import pytest
from test_sprint3 import flow, funded, signed
from app.models import (
    Application,
    Engagement,
    Job,
    User,
    WorkerProfile,
    EscrowRecord,
    LedgerEntry,
    AdminAuditLog,
)
from app.services.application_service import engagement
from app.services.lifecycle_service import run_lifecycle_sweeps
from app.services.trust_service import recalculate_trust
from app.services.kyc_service import valid_number
from app.db.seed import seed


def test_passport():
    assert valid_number("PASSPORT", "B1234567")
    assert not valid_number("PASSPORT", "B12345678")


def test_lock_and_overlap(flow, db):
    call, e = flow
    signed(call)
    job = (
        db.query(Job)
        .filter(
            Job.employer_id == e.employer_id, ~Job.id.in_(db.query(Application.job_id))
        )
        .first()
    )
    path = f"/jobs/{job.id}"
    call("e", path, body={"compensation_min": 1}, method="PATCH")
    job.start_date = e.scheduled_start_at.date()
    db.commit()
    a = call("w", path + "/apply", 201)
    assert a["has_schedule_conflict"] and a["conflict_summary"]
    assert call("e", path + "/applications", method="GET")[0]["has_schedule_conflict"]
    for k in [
        "compensation_max",
        "locality_id",
        "city_id",
        "duration_text",
        "pay_frequency",
    ]:
        call("e", path, 409, {k: "99999"}, "PUT")
    call("e", path, body={"description": "Updated instructions"}, method="PATCH")


def balanced(db, e):
    s = db.query(EscrowRecord).filter_by(engagement_id=e.id).one()
    rows = db.query(LedgerEntry).filter_by(escrow_id=s.id).all()
    assert sum(r.amount if r.entry_type == "CREDIT" else -r.amount for r in rows) == 0
    credits = {
        r.account_bucket: r.amount
        for r in rows
        if r.entry_type == "CREDIT" and r.note != "Funding"
    }
    assert sum(credits.values()) == s.gross_amount
    return credits


def test_otp_attendance(flow, db):
    call, e = flow
    e.planned_days = 3
    db.commit()
    funded(call, e)
    url = f"/engagements/{e.id}"
    pin = call("e", url, method="GET")["start_otp_code"]
    assert len(pin) == 4 and pin.isdigit()
    for path in [url, "/engagements/my?role=worker"]:
        data = call("w", path, method="GET")
        assert (data[0] if isinstance(data, list) else data)["start_otp_code"] is None
    call(
        "w", "verify-arrival", 400, dict(otp_code=str((int(pin) + 1) % 10000).zfill(4))
    )
    call("e", "verify-arrival", 403, dict(otp_code=pin))
    result = call("w", "verify-arrival", body=dict(otp_code=pin))
    assert result["verified_days"] == 1 and result["escrow"]["status"] == "WORK_STARTED"
    call("e", "report-no-show", 409)
    call("w", "attendance/check-in", 409)
    row = call("w", "attendance/check-in", body=dict(work_date="2026-01-01"))
    path = f"attendance/{row['id']}/verify"
    call("w", path, 403)
    call("e", path)
    call("e", path, 409)
    assert call("w", "attendance", method="GET")["verified_days"] == 2
    assert call("e", "pro-rata-settle")["status"] == "COMPLETED"
    c = balanced(db, e)
    earned = round(e.agreed_amount * 2 / 3, 2)
    assert c["WORKER_PAYOUT"] + c["PLATFORM_FEE"] == earned
    assert c["EMPLOYER_SANDBOX"] == e.agreed_amount - earned


@pytest.mark.parametrize("hours", [12, 25])
def test_cancel(flow, db, hours):
    call, e = flow
    e.scheduled_start_at = datetime.now(UTC) + timedelta(hours=hours)
    e.planned_days = 3
    db.commit()
    funded(call, e)
    call("w", "cancel", 403)
    preview = call("e", "settlement-preview?action=cancel", method="GET")
    result = call("e", "cancel")
    assert (
        result["cancellation_policy_applied"]
        == preview["policy"]
        == ("STANDARD_FULL_REFUND" if hours >= 24 else "LATE_CANCEL_COMPENSATION")
    )
    call("e", "cancel", 409)
    c = balanced(db, e)
    assert "PLATFORM_FEE" not in c
    assert c.get("WORKER_PAYOUT", 0) == (
        e.agreed_amount * Decimal(".05") if hours < 24 else 0
    )


def test_no_show_and_standby(flow, db):
    call, e = flow
    job = db.get(Job, e.job_id)
    job.vacancies = 1
    job.status = "FILLED"
    backup = (
        db.query(User)
        .filter(User.id.notin_([e.worker_id, e.employer_id]), User.is_admin == False)
        .first()
    )
    a = Application(job_id=job.id, worker_id=backup.id, status="SHORTLISTED")
    db.add(a)
    db.commit()
    funded(call, e)
    assert call("e", f"/applications/{a.id}/standby")["is_standby"]
    path = f"/jobs/{job.id}/applications/{a.id}/promote-standby"
    call("e", path, 409)
    call("e", "report-no-show")
    call("e", "report-no-show", 409)
    assert job.status == "OPEN" and job.vacancies_filled == 0
    assert balanced(db, e) == {"EMPLOYER_SANDBOX": e.agreed_amount}
    p = db.query(WorkerProfile).one()
    assert p.no_show_count == 1 and p.trust_tier == "BRONZE"
    assert call("e", path)["status"] == "ACCEPTED"
    assert job.status == "FILLED"


def test_timeout(flow, db):
    call, e = flow
    job = db.get(Job, e.job_id)
    job.vacancies = 1
    job.status = "FILLED"
    now = e.signature_expires_at
    zombie = db.query(Job).filter_by(status="OPEN").first()
    zombie.start_date = now.date() - timedelta(days=1)
    result = run_lifecycle_sweeps(db, now)
    assert result["expired_jobs"] == result["timed_out_offers"] == 1
    assert (
        zombie.status == "EXPIRED"
        and job.status == "OPEN"
        and e.cancellation_policy_applied == "SIGNATURE_TIMEOUT"
    )
    assert not any(run_lifecycle_sweeps(db, now).values())
    call("x", "/admin/lifecycle-sweeps")
    assert db.query(AdminAuditLog).one().action_type == "LIFECYCLE_SWEEPS"


def test_auto_release(flow, db):
    call, e = flow
    funded(call, e)
    call("w", "start-work")
    call("w", "request-completion")
    assert e.auto_release_at - e.completion_requested_at == timedelta(hours=48)
    assert not run_lifecycle_sweeps(db, e.auto_release_at - timedelta(seconds=1))[
        "auto_released_engagements"
    ]
    assert run_lifecycle_sweeps(db, e.auto_release_at)["auto_released_engagements"] == 1
    assert e.status == "COMPLETED"
    balanced(db, e)


@pytest.mark.parametrize("held", [True, False])
def test_safety(flow, db, held):
    call, e = flow
    if held:
        funded(call, e)
    else:
        signed(call)
    assert call("w", "safety-report")["safety_flagged"]
    if held:
        assert db.query(EscrowRecord).one().status == "DISPUTED"
    seed(db, demo=True)
    rows = call("x", "/admin/disputes", method="GET")["items"]
    assert rows[0]["priority"] == "URGENT_SAFETY" and rows[1]["priority"] == "NORMAL"
    call("e", "cancel", 409)


def test_chat(flow):
    call, e = flow
    c = call("w", "/conversations", body=dict(job_id=e.job_id, worker_id=e.worker_id))
    url = f"/conversations/{c['id']}/messages"
    for body in ["9876543210", "test@okaxis"]:
        assert call("w", url, body=dict(body=body))["safety_warning"]
    assert all(m["safety_warning"] for m in call("e", url, method="GET"))
    funded(call, e)
    assert not call("w", url, body=dict(body="test@ybl"))["safety_warning"]


def test_trust(flow, db):
    call, e = flow
    p = db.query(WorkerProfile).one()
    p.verification_status = "PENDING"
    assert recalculate_trust(db, p.user_id).trust_tier == "UNVERIFIED"
    p.verification_status = "VERIFIED"
    assert recalculate_trust(db, p.user_id).trust_tier == "BRONZE"
    scores = dict(punctuality=5, work_quality=4, conduct=5, reliability=5)
    for i in range(1, 11):
        if i > 1:
            j = (
                db.query(Job)
                .filter(
                    Job.employer_id == e.employer_id,
                    ~Job.id.in_(db.query(Application.job_id)),
                )
                .first()
            )
            a = Application(job_id=j.id, worker_id=p.user_id, status="ACCEPTED")
            db.add(a)
            db.flush()
            e = engagement(j, a)
            db.add(e)
        e.status = "COMPLETED"
        db.commit()
        path = f"/engagements/{e.id}/reviews"
        data = dict(rating=5, comment="Excellent", behavioral_ratings=scores)
        if i == 1:
            call("e", path, 422, dict(data, behavioral_ratings={"conduct": 6}))
        call("e", path, body=data)
        if i in [2, 5, 10]:
            assert p.trust_tier == {2: "SILVER", 5: "GOLD", 10: "ELITE"}[i]
    assert p.behavioral_summary_json == scores
    e.status = "CANCELLED"
    e.no_show_reported_at = datetime.now(UTC)
    assert recalculate_trust(db, p.user_id).trust_tier == "GOLD"
