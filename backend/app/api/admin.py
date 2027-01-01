from datetime import date
from fastapi.responses import StreamingResponse
from typing import Annotated, Literal
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from app.api.engagements import DB, Actor
from app.core.dependencies import require_admin
from app.models import User, Dispute
from app.models.enums import DocumentStatus, Workspace, DisputeStatus, JobStatus
from app.schemas.admin import ResponseInput, Review, Resolution, UserStatus, JobAction
from app.services import admin_service as service

participants = APIRouter()


@participants.post("/api/disputes/{dispute_id}/respond")
def respond(dispute_id: int, data: ResponseInput, db: DB, user: Actor):
    return service.respond(db, user, dispute_id, data)


router = APIRouter(
    prefix="/api/admin", tags=["Admin"], dependencies=[Depends(require_admin)]
)
Admin = Annotated[User, Depends(require_admin)]


def paging(page: int = Query(1, ge=1), limit: int = Query(20, ge=1, le=100)):
    return page, limit


Page = Annotated[tuple, Depends(paging)]


@router.get("/overview")
def overview(db: DB):
    return service.overview(db)


@router.get("/verifications")
def verifications(
    db: DB,
    p: Page,
    status: DocumentStatus | None = None,
    profile_type: Workspace | None = None,
):
    return service.verifications(db, p, status, profile_type)


@router.post("/verifications/{doc_id}/review")
def review(doc_id: int, data: Review, db: DB, user: Admin):
    return service.review(db, user, doc_id, data)


@router.get("/disputes")
def disputes(db: DB, p: Page, status: DisputeStatus | None = None):
    stmt = select(Dispute).order_by(
        (Dispute.priority == "URGENT_SAFETY").desc(), Dispute.id.desc()
    )
    if status:
        stmt = stmt.filter_by(status=status)
    return service.page(db, stmt, p, lambda d: service.dossier(db, d))


@router.get("/disputes/{dispute_id}")
def detail(dispute_id: int, db: DB):
    return service.dossier(db, db.get(Dispute, dispute_id))


@router.post("/disputes/{dispute_id}/resolve")
def resolve(dispute_id: int, data: Resolution, db: DB, user: Admin):
    return service.resolve(db, user, dispute_id, data)


@router.get("/users")
def users(
    db: DB, p: Page, q: str = "", status: Literal["active", "suspended"] | None = None
):
    return service.users(db, p, q, status)


@router.patch("/users/{user_id}/status")
def change_status(user_id: int, data: UserStatus, db: DB, user: Admin):
    return service.change_status(db, user, user_id, data)


@router.get("/jobs")
def jobs(
    db: DB,
    p: Page,
    q: str = "",
    status: JobStatus | None = None,
    city_id: int | None = None,
):
    return service.jobs(db, p, q, status, city_id)


@router.patch("/jobs/{job_id}/moderate")
def moderate(job_id: int, data: JobAction, db: DB, user: Admin):
    return service.moderate(db, user, job_id, data)


@router.get("/audit-logs")
def logs(
    db: DB,
    action: str = "",
    target_type: str = "",
    page: int = Query(1, ge=1),
    limit: int = Query(25, ge=1, le=100),
):
    return service.logs(db, (page, limit), action, target_type)


@router.post("/lifecycle-sweeps")
def sweep(db: DB, user: Admin):
    from app.services.lifecycle_service import run_lifecycle_sweeps

    counts = run_lifecycle_sweeps(db)
    service.record(db, user, "LIFECYCLE_SWEEPS", "marketplace", 0, counts)
    return counts


def filters(
    q: str = "",
    user_id: int | None = None,
    email: str = "",
    category: str = "",
    event_type: str = "",
    entity_type: str = "",
    date_from: date | None = None,
    date_to: date | None = None,
):
    return service.activity_query(
        q, user_id, email, category, event_type, entity_type, date_from, date_to
    )


Activity = Annotated[object, Depends(filters)]


@router.get("/activity")
def activity(
    db: DB,
    stmt: Activity,
    page: int = Query(1, ge=1),
    limit: int = Query(25, ge=1, le=100),
):
    return service.page(db, stmt, (page, limit), service.event_data)


@router.get("/activity/export.csv")
def export(db: DB, stmt: Activity):
    return StreamingResponse(
        service.activity_csv(db, stmt),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="activity.csv"'},
    )


@router.get("/users/{user_id}/inspector")
def inspector(user_id: int, db: DB):
    return service.inspector(db, user_id)
