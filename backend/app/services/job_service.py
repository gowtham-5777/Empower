from app.services.activity_service import track
from app.models import (
    Application,
    City,
    Job,
    JobCategory,
    Locality,
    User,
    WorkerProfile,
)
from app.models.enums import EmployerType
from app.schemas.job import JobInput
from app.services.matching_service import calculate_match
from fastapi import HTTPException
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
from sqlalchemy import String, cast, func, or_, select


def get_job(db, job_id, owner=None, lock=False):
    stmt = select(Job).where(Job.id == job_id)
    if lock:
        stmt = stmt.with_for_update().execution_options(populate_existing=True)
    job = db.scalar(stmt)
    if not job:
        raise HTTPException(404, "Job not found")
    if owner and job.employer_id != owner.user_id:
        raise HTTPException(403, "Only the job owner may do that")
    return job


def check_bulk(owner, data):
    if data.is_bulk_campaign or data.vacancies > 5:
        if owner.employer_type != EmployerType.ORGANIZATION:
            raise HTTPException(
                403,
                "Bulk campaigns and more than five vacancies require an organization",
            )
        if owner.verification_status != "VERIFIED":
            raise HTTPException(
                403, "Verify your business GSTIN or Trade License before bulk hiring."
            )


def save(db, owner, data, job=None):
    if job:
        from decimal import Decimal, InvalidOperation

        active = db.scalar(
            select(Application.id).where(
                Application.job_id == job.id,
                Application.status.in_(("APPLIED", "SHORTLISTED", "ACCEPTED")),
            )
        )
        if active:
            for key in (
                "compensation_min",
                "compensation_max",
                "pay_frequency",
                "city_id",
                "locality_id",
                "duration_text",
            ):
                if key not in data:
                    continue
                old = getattr(job, key)
                try:
                    same = old == (
                        Decimal(str(data[key]))
                        if isinstance(old, (Decimal, int))
                        else data[key]
                    )
                except InvalidOperation:
                    same = False
                if not same:
                    raise HTTPException(
                        409,
                        "Core pay, location, and duration are locked once workers have applied",
                    )
        if job.status == "FILLED" or job.vacancies_filled:
            if (
                set(data) == {"description"}
                and job.status in ("OPEN", "FILLED")
                and isinstance(data["description"], str)
                and 0 < len(data["description"].strip()) <= 10000
            ):
                job.description = data["description"].strip()
                track(
                    db,
                    owner.user_id,
                    "EMPLOYER",
                    "JOB",
                    "JOB_UPDATED",
                    "job",
                    job.id,
                    "Clarified a job description.",
                )
                db.commit()
                return job
            raise HTTPException(409, "Only description clarifications are allowed")
        if job.status not in ("DRAFT", "OPEN"):
            raise HTTPException(409, "This job can no longer be edited")
        try:
            data = JobInput.model_validate(
                JobInput.model_validate(job).model_dump() | data
            )
        except ValidationError as exc:
            raise RequestValidationError(exc.errors(include_context=False))
        if data.status != job.status:
            raise HTTPException(409, "Use a job status action")
    check_bulk(owner, data)
    city = db.get(City, data.city_id)
    locality = db.get(Locality, data.locality_id)
    if (
        not city
        or not city.is_active
        or not locality
        or locality.city_id != city.id
        or not db.get(JobCategory, data.category_id)
    ):
        raise HTTPException(422, "Choose a valid city, locality and category")
    job = job or Job(employer_id=owner.user_id)
    for field, value in data.model_dump().items():
        setattr(job, field, value)
    new = job.id is None
    db.add(job)
    db.flush()
    track(
        db,
        owner.user_id,
        "EMPLOYER",
        "JOB",
        "JOB_CREATED" if new else "JOB_UPDATED",
        "job",
        job.id,
        "Created a job." if new else "Updated a job.",
        city_id=job.city_id,
    )
    if new and job.status == "OPEN":
        track(
            db,
            owner.user_id,
            "EMPLOYER",
            "JOB",
            "JOB_PUBLISHED",
            "job",
            job.id,
            "Published a job.",
            status="OPEN",
        )
    db.commit()
    return job


def transition(db, job, action):
    allowed = {
        "publish": (("DRAFT",), "OPEN"),
        "close": (("OPEN",), "CLOSED"),
        "cancel": (("DRAFT", "OPEN"), "CANCELLED"),
    }
    states, target = allowed[action]
    if job.status not in states or (action == "cancel" and job.vacancies_filled):
        raise HTTPException(409, "Invalid job transition")
    if action == "publish":
        check_bulk(db.get(User, job.employer_id).employer_profile, job)
    job.status = target
    verb = {"publish": "published", "cancel": "cancelled", "close": "closed"}[action]
    track(
        db,
        job.employer_id,
        "EMPLOYER",
        "JOB",
        "JOB_" + verb.upper(),
        "job",
        job.id,
        verb.capitalize() + " a job.",
        status=target,
    )
    db.commit()
    return job


def summary(job, worker=None):
    result = {key: getattr(job, key) for key in JobInput.model_fields}
    result.update(
        id=job.id,
        is_sample_listing=job.is_sample_listing,
        employer_id=job.employer_id,
        vacancies_filled=job.vacancies_filled,
        created_at=job.created_at,
    )
    if worker:
        result.update(calculate_match(worker, job))
    return result


def listings(db, filters, worker, recommended=False):
    best = recommended or filters.sort_by == "best_match"
    if best and not worker:
        raise HTTPException(403, "Complete worker onboarding for matches")
    stmt = (
        select(
            Job,
            City.name,
            Locality.name,
            JobCategory.name,
            JobCategory.requires_license,
        )
        .join(City, Job.city_id == City.id)
        .join(Locality, Job.locality_id == Locality.id)
        .join(JobCategory, Job.category_id == JobCategory.id)
        .where(Job.status == "OPEN", City.is_active)
    )
    if recommended:
        stmt = stmt.where(Job.employer_id != worker.user_id)
    for key in (
        "city_id",
        "locality_id",
        "category_id",
        "employment_type",
        "pay_frequency",
        "is_bulk_campaign",
    ):
        value = getattr(filters, key)
        if value is not None:
            stmt = stmt.where(getattr(Job, key) == value)
    if filters.q.strip():
        stmt = stmt.where(
            or_(
                *(
                    field.icontains(filters.q.strip(), autoescape=True)
                    for field in (
                        Job.title,
                        Job.description,
                        cast(Job.required_skills, String),
                    )
                )
            )
        )
    if filters.min_pay is not None:
        stmt = stmt.where(Job.compensation_max >= filters.min_pay)
    if filters.max_pay is not None:
        stmt = stmt.where(Job.compensation_min <= filters.max_pay)
    start = (filters.page - 1) * filters.limit
    if not best:
        total = db.scalar(select(func.count()).select_from(stmt.subquery()))
        if filters.sort_by == "highest_pay":
            stmt = stmt.order_by(Job.compensation_max.desc())
        stmt = stmt.offset(start).limit(filters.limit)
    items = [
        dict(
            summary(job, worker),
            city=city,
            locality=locality,
            category=category,
            requires_license=licensed,
        )
        for job, city, locality, category, licensed in db.execute(
            stmt.order_by(Job.created_at.desc(), Job.id.desc())
        )
    ]
    if best:
        total = len(items)
        items.sort(key=lambda x: -x["match_score"])
        items = items[start : start + filters.limit]
    return {
        "items": items,
        "total": total,
        "page": filters.page,
        "limit": filters.limit,
    }


def own_jobs(db, owner, status):
    count = (
        select(func.count(Application.id))
        .where(Application.job_id == Job.id)
        .scalar_subquery()
    )
    stmt = select(Job, count).where(Job.employer_id == owner.user_id)
    if status:
        stmt = stmt.where(Job.status == status)
    return [
        dict(summary(job), applicant_count=n)
        for job, n in db.execute(stmt.order_by(Job.id.desc()))
    ]


def candidate(worker, phone, status):
    return {
        "user_id": worker.user_id,
        "full_name": worker.full_name,
        "skills": worker.skills,
        "experience_years": worker.experience_years,
        **{
            k: getattr(worker, k)
            for k in (
                "trust_tier",
                "behavioral_summary_json",
                "completion_rate_pct",
                "no_show_count",
                "completed_engagements_count",
                "on_time_rate_pct",
            )
        },
        "verification_status": worker.verification_status,
        "avg_rating": worker.avg_rating,
        "phone": (
            phone if status in ("SHORTLISTED", "ACCEPTED") else "******" + phone[-4:]
        ),
    }


def recommendations(db, job, limit):
    state = (
        select(Application.status)
        .where(
            Application.job_id == job.id, Application.worker_id == WorkerProfile.user_id
        )
        .order_by(Application.id.desc())
        .limit(1)
        .scalar_subquery()
    )
    stmt = (
        select(WorkerProfile, User.phone, state)
        .join(User, WorkerProfile.user_id == User.id)
        .where(
            User.is_active,
            WorkerProfile.onboarding_completed,
            WorkerProfile.availability_status == "AVAILABLE",
            WorkerProfile.city_id == job.city_id,
            User.id != job.employer_id,
        )
        .order_by(User.id)
    )
    rows = [
        dict(worker=candidate(w, phone, status), **calculate_match(w, job))
        for w, phone, status in db.execute(stmt)
        if job.category_id in w.primary_category_ids
    ]
    return sorted(rows, key=lambda row: -row["match_score"])[:limit]
