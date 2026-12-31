from typing import Annotated

from app.core.dependencies import (
    get_current_user,
    require_employer_profile,
    require_worker_profile,
)
from app.core.rate_limit import limiter
from app.core.security import COOKIE_NAME
from app.db.session import get_db
from app.models.enums import JobStatus
from app.schemas.job import Discovery, JobInput
from app.services import job_service as service
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

router = APIRouter(prefix="/api/jobs", tags=["jobs"])
DB = Annotated[Session, Depends(get_db)]
Owner = Annotated[object, Depends(require_employer_profile)]


def optional_user(request: Request, db: DB):
    if request.cookies.get(COOKIE_NAME):
        return get_current_user(request, db)


def viewer(user):
    if user and user.worker_profile and user.worker_profile.onboarding_completed:
        return user.worker_profile


@router.post("", status_code=201)
@limiter.limit("30/minute")
def create(request: Request, data: JobInput, db: DB, owner: Owner):
    return service.summary(service.save(db, owner, data))


@router.get("")
def discover(
    db: DB,
    filters: Annotated[Discovery, Query()],
    user: Annotated[object, Depends(optional_user)],
):
    return service.listings(db, filters, viewer(user))


@router.get("/recommended")
def recommended(
    db: DB,
    filters: Annotated[Discovery, Query()],
    worker: Annotated[object, Depends(require_worker_profile)],
):
    return service.listings(db, filters, worker, True)


@router.get("/my")
def my_jobs(db: DB, owner: Owner, status: JobStatus | None = None):
    return service.own_jobs(db, owner, status)


@router.get("/{job_id}")
def detail(job_id: int, db: DB, user: Annotated[object, Depends(optional_user)]):
    job = service.get_job(db, job_id)
    if job.status != "OPEN" and (not user or user.id != job.employer_id):
        raise HTTPException(404, "Job not found")
    return service.summary(job, viewer(user))


@router.patch("/{job_id}")
@router.put("/{job_id}")
def edit(job_id: int, data: dict, db: DB, owner: Owner):
    job = service.get_job(db, job_id, owner, True)
    return service.summary(service.save(db, owner, data, job))


@router.get("/{job_id}/recommended-workers")
def workers(job_id: int, db: DB, owner: Owner, limit: int = Query(20, ge=1, le=100)):
    return service.recommendations(db, service.get_job(db, job_id, owner), limit)


@router.post("/{job_id}/publish")
def publish(job_id: int, db: DB, owner: Owner):
    return service.summary(
        service.transition(db, service.get_job(db, job_id, owner, True), "publish")
    )


@router.post("/{job_id}/close")
def close(job_id: int, db: DB, owner: Owner):
    return service.summary(
        service.transition(db, service.get_job(db, job_id, owner, True), "close")
    )


@router.post("/{job_id}/cancel")
def cancel(job_id: int, db: DB, owner: Owner):
    return service.summary(
        service.transition(db, service.get_job(db, job_id, owner, True), "cancel")
    )
