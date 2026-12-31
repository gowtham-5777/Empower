from decimal import ROUND_HALF_UP, Decimal

from app.models import Application, Engagement, Job, Notification, User, WorkerProfile
from app.schemas.job import JobInput
from app.services.job_service import candidate, get_job, summary
from app.services.matching_service import calculate_match
from fastapi import HTTPException
from sqlalchemy import select

ACTIVE = ("APPLIED", "SHORTLISTED", "ACCEPTED")
TRANSITIONS = {
    "APPLIED": {"SHORTLISTED", "ACCEPTED", "REJECTED", "WITHDRAWN"},
    "SHORTLISTED": {"ACCEPTED", "REJECTED", "WITHDRAWN"},
}


def record(app):
    return {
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
    app = Application(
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
    return Engagement(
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


def change(db, job_id, ids, target, *, owner=None, worker=None):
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
    db.commit()
    return [record(a) for a in apps]
