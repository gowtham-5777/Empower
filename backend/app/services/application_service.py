import re
from datetime import UTC, datetime, timedelta, timezone, time
from decimal import ROUND_HALF_UP, Decimal

from app.services.activity_service import track
from app.models import Application, Engagement, Job, Notification, User, WorkerProfile
from app.schemas.job import JobInput
from app.services.job_service import candidate, get_job, summary
from app.services.matching_service import calculate_match
from fastapi import HTTPException
from sqlalchemy import select
from app.models import JobCategory
from app.services.readiness import readiness

ACTIVE = ("APPLIED", "SHORTLISTED", "ACCEPTED")
TRANSITIONS = {
    "APPLIED": {"SHORTLISTED", "ACCEPTED", "REJECTED", "WITHDRAWN"},
    "SHORTLISTED": {"ACCEPTED", "REJECTED", "WITHDRAWN"},
}


def record(app):
    return {
        "is_standby": app.is_standby,
        "has_schedule_conflict": app.has_schedule_conflict,
        "conflict_summary": app.conflict_summary,
        "id": app.id,
        "job_id": app.job_id,
        "worker_id": app.worker_id,
        "status": app.status,
        "cover_note": app.cover_note,
        "applied_at": app.applied_at,
        "match_score": int(app.match_score),
        "match_reasons": app.match_reasons,
    }


def apply(db, job_id, worker, note):
    job = get_job(db, job_id, lock=True)
    if job.is_sample_listing:
        raise HTTPException(400, "This is a curated pilot showcase listing. Switch to Employer mode to post a live job and test the full hiring & escrow workflow.")
    if job.employer_id == worker.user_id:
        raise HTTPException(403, "You cannot apply to your own job")
    if job.status != "OPEN":
        raise HTTPException(409, "This job is not open")
    if db.scalar(
        select(Application.id).where(
            Application.job_id == job_id,
            Application.worker_id == worker.user_id,
            Application.status.in_(ACTIVE),
        )
    ):
        raise HTTPException(409, "You already applied for this job")
    ready = readiness(db, worker)
    if not ready["can_apply"]:
        raise HTTPException(
            403,
            dict(
                message="Complete your profile and verify your identity.",
                missing=ready["missing"],
            ),
        )
    if db.get(JobCategory, job.category_id).requires_license and (
        not ready["has_valid_driving_license"]
        or ready["driving_license_expiry"] < job.start_date
    ):
        raise HTTPException(
            403, "Active, unexpired Driving License required for this job category"
        )
    conflict = None
    end = job.start_date + timedelta(days=duration(job.duration_text))
    for e in db.scalars(
        select(Engagement).filter_by(worker_id=worker.user_id, status="ACTIVE")
    ):
        start = (
            local_date(e.scheduled_start_at)
            if e.scheduled_start_at
            else db.get(Job, e.job_id).start_date
        )
        if start < end and job.start_date < start + timedelta(days=e.planned_days):
            conflict = f"Overlaps another commitment starting {start} ({e.planned_days} day(s))."
            break
    app = Application(
        has_schedule_conflict=bool(conflict),
        conflict_summary=conflict,
        job_id=job.id,
        worker_id=worker.user_id,
        cover_note=note,
        **calculate_match(worker, job),
    )
    db.add_all(
        [
            app,
            Notification(
                user_id=job.employer_id,
                title="New application",
                body=f"{worker.full_name} applied for {job.title}",
                link_path=f"/employer/jobs/{job.id}/applicants",
            ),
        ]
    )
    db.flush()
    track(
        db,
        worker.user_id,
        "WORKER",
        "APPLICATION",
        "APPLICATION_SUBMITTED",
        "application",
        app.id,
        "Applied for a job.",
        job_id=job_id,
    )
    db.commit()
    return record(app)


def mine(db, worker):
    stmt = (
        select(Application, Job)
        .join(Job)
        .where(Application.worker_id == worker.user_id)
        .order_by(Application.id.desc())
    )
    return [dict(record(app), job=summary(job)) for app, job in db.execute(stmt)]


def applicants(db, job, status, sort_by):
    stmt = (
        select(Application, WorkerProfile, User.phone)
        .join(WorkerProfile, WorkerProfile.user_id == Application.worker_id)
        .join(User, User.id == Application.worker_id)
        .where(Application.job_id == job.id)
    )
    if status:
        stmt = stmt.where(Application.status == status)
    if sort_by == "match_score":
        stmt = stmt.order_by(Application.match_score.desc())
    return [
        dict(record(app), worker=candidate(w, phone, app.status))
        for app, w, phone in db.execute(stmt.order_by(Application.id.desc()))
    ]


def engagement(job, app):
    amount = job.compensation_min
    pct = 6 if amount < 1000 else 5 if amount < 5000 else 4 if amount < 20000 else 3
    fee = (amount * pct / 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    terms = JobInput.model_validate(job).model_dump(mode="json", exclude={"status"})
    now = datetime.now(UTC)
    return Engagement(
        signature_expires_at=now + timedelta(hours=24),
        scheduled_start_at=(
            datetime.combine(job.start_date, time(9), IST).astimezone(UTC)
            if job.start_date
            else now + timedelta(hours=48)
        ),
        planned_days=duration(job.duration_text),
        job_id=job.id,
        application_id=app.id,
        worker_id=app.worker_id,
        employer_id=job.employer_id,
        agreed_amount=amount,
        platform_fee_pct=pct,
        platform_fee_amount=fee,
        net_worker_amount=amount - fee,
        contract_terms_json=terms,
        status="PENDING_SIGNATURE",
    )


def application_job(db, app_id):
    job_id = db.scalar(select(Application.job_id).where(Application.id == app_id))
    if job_id is None:
        raise HTTPException(404, "Application not found")
    return job_id


def change(
    db, job_id, ids, target, *, owner=None, worker=None, promote=False, bulk=False
):
    # Authentication has already begun the session transaction. All writers
    # acquire the parent lock first, then read fresh application states.
    job = get_job(db, job_id, owner, lock=True)
    apps = list(
        db.scalars(
            select(Application)
            .where(Application.job_id == job.id, Application.id.in_(ids))
            .order_by(Application.id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
    )
    if len(apps) != len(ids):
        raise HTTPException(404, "Application not found on this job")
    if worker and any(a.worker_id != worker.user_id for a in apps):
        raise HTTPException(403, "Only the applicant may withdraw")
    if target == "STANDBY" or promote:
        a = apps[0]
        if a.status != "SHORTLISTED" or (promote and not a.is_standby):
            raise HTTPException(409, "A shortlisted backup is required")
        if not promote:
            a.is_standby = not a.is_standby
            track(
                db,
                owner.user_id,
                "EMPLOYER",
                "APPLICATION",
                "APPLICATION_STANDBY",
                "application",
                a.id,
                "Updated standby selection.",
            )
            db.commit()
            return [record(a)]
    if any(target not in TRANSITIONS.get(a.status, set()) for a in apps):
        raise HTTPException(409, "Invalid application transition")
    if target in ("SHORTLISTED", "ACCEPTED") and job.status != "OPEN":
        raise HTTPException(409, "Job is not open")
    if target == "ACCEPTED":
        if job.vacancies_filled + len(apps) > job.vacancies:
            raise HTTPException(
                409, "Not enough remaining vacancies for this selection"
            )
        for app in apps:
            db.add(engagement(job, app))
        job.vacancies_filled += len(apps)
        if job.vacancies_filled == job.vacancies:
            job.status = "FILLED"
    for app in apps:
        app.is_standby = False
        app.status = target
        if owner:
            db.add(
                Notification(
                    user_id=app.worker_id,
                    title=f"Application {target.lower()}",
                    body=job.title
                    + (
                        " • Agreement pending signature" if target == "ACCEPTED" else ""
                    ),
                    link_path="/worker/applications",
                )
            )
    if bulk:
        track(
            db,
            owner.user_id,
            "EMPLOYER",
            "APPLICATION",
            "APPLICATION_BULK_ACTION",
            "job",
            job_id,
            f"{target.capitalize()} {len(ids)} application(s).",
            application_ids=ids,
            status=target,
        )
    else:
        track(
            db,
            (worker or owner).user_id,
            "WORKER" if worker else "EMPLOYER",
            "APPLICATION",
            "STANDBY_PROMOTED" if promote else "APPLICATION_" + target,
            "application",
            ids[0],
            "Promoted a standby applicant."
            if promote
            else "Application " + target.lower() + ".",
            job_id=job_id,
        )
    db.commit()
    return [record(a) for a in apps]


IST = timezone(timedelta(hours=5, minutes=30))


def local_date(dt):
    return (dt if dt.tzinfo else dt.replace(tzinfo=UTC)).astimezone(IST).date()


def duration(text):
    match = re.search(r"\b(\d{1,4})[ -]*(day|week|month)s?\b", text or "", re.I)
    return (
        max(1, int(match[1]) * {"day": 1, "week": 7, "month": 30}[match[2].lower()])
        if match
        else 1
    )


def release_engagement_seat(db, job_id):
    db.flush()
    job = get_job(db, job_id, lock=True)
    job.vacancies_filled = max(0, job.vacancies_filled - 1)
    if job.status == "FILLED" and job.vacancies_filled < job.vacancies:
        job.status = "OPEN"
    if job.status == "OPEN" and db.scalar(
        select(Application.id).filter_by(
            job_id=job_id, status="SHORTLISTED", is_standby=True
        )
    ):
        db.add(
            Notification(
                user_id=job.employer_id,
                title="Standby applicants ready to promote",
                body=job.title,
                link_path=f"/employer/jobs/{job_id}/applicants",
            )
        )
