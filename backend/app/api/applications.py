from typing import Annotated, Literal

from app.api.jobs import DB, Owner
from app.core.dependencies import require_worker_profile
from app.core.rate_limit import limiter
from app.models.enums import ApplicationStatus
from app.schemas.application import Apply, Batch, Decision
from app.services import application_service as service
from app.services.job_service import get_job
from fastapi import APIRouter, Depends, Request

router = APIRouter(prefix="/api", tags=["applications"])
Worker = Annotated[object, Depends(require_worker_profile)]


@router.post("/jobs/{job_id}/apply", status_code=201)
@limiter.limit("30/minute")
def apply(
    request: Request, job_id: int, db: DB, worker: Worker, data: Apply | None = None
):
    return service.apply(db, job_id, worker, data.cover_note if data else "")


@router.get("/applications/my")
def my_applications(db: DB, worker: Worker):
    return service.mine(db, worker)


@router.post("/applications/{application_id}/withdraw")
def withdraw(application_id: int, db: DB, worker: Worker):
    return service.change(
        db,
        service.application_job(db, application_id),
        [application_id],
        "WITHDRAWN",
        worker=worker,
    )[0]


@router.get("/jobs/{job_id}/applications")
def applicants(
    job_id: int,
    db: DB,
    owner: Owner,
    status: ApplicationStatus | None = None,
    sort_by: Literal["match_score", "newest"] = "match_score",
):
    return service.applicants(db, get_job(db, job_id, owner), status, sort_by)


@router.patch("/applications/{application_id}")
def decide(application_id: int, data: Decision, db: DB, owner: Owner):
    return service.change(
        db,
        service.application_job(db, application_id),
        [application_id],
        data.status,
        owner=owner,
    )[0]


@router.post("/jobs/{job_id}/applications/bulk-action")
def bulk(job_id: int, data: Batch, db: DB, owner: Owner):
    target = {"SHORTLIST": "SHORTLISTED", "ACCEPT": "ACCEPTED", "REJECT": "REJECTED"}[
        data.action
    ]
    return service.change(
        db, job_id, data.application_ids, target, owner=owner, bulk=True
    )


@router.post("/applications/{application_id}/standby")
def standby(application_id: int, db: DB, owner: Owner):
    return service.change(
        db,
        service.application_job(db, application_id),
        [application_id],
        "STANDBY",
        owner=owner,
    )[0]


@router.post("/jobs/{job_id}/applications/{application_id}/promote-standby")
def promote(job_id: int, application_id: int, db: DB, owner: Owner):
    return service.change(
        db, job_id, [application_id], "ACCEPTED", owner=owner, promote=True
    )[0]
