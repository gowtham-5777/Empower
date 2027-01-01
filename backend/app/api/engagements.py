from typing import Annotated, Literal
from app.schemas.engagement import Arrival, CheckIn, Safety
from app.services import execution_service as execution

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models import User
from app.schemas.engagement import Agreement, DisputeInput, Role
from app.services import engagement_service as service
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

DB = Annotated[Session, Depends(get_db)]
Actor = Annotated[User, Depends(get_current_user)]
router = APIRouter(prefix="/api/engagements", tags=["Agreements"])


@router.get("/my", response_model=list[Agreement])
def mine(role: Role, db: DB, user: Actor):
    return service.mine(db, user.id, role)


@router.get("/{engagement_id}", response_model=Agreement)
def detail(engagement_id: int, db: DB, user: Actor):
    return service.describe(
        db, service.participant(db, engagement_id, user.id), user.id
    )


def locked(engagement_id: int, db: DB, user: Actor):
    return service.participant(db, engagement_id, user.id, lock=True)


Locked = Annotated[object, Depends(locked)]


@router.post("/{engagement_id}/sign", response_model=Agreement)
def sign(db: DB, user: Actor, e: Locked):
    return service.change(db, e, user.id, "sign")


@router.post("/{engagement_id}/start-work", response_model=Agreement)
def start_work(db: DB, user: Actor, e: Locked, data: Arrival | None = None):
    return service.change(db, e, user.id, "start-work", data)


@router.post("/{engagement_id}/request-completion", response_model=Agreement)
def request_completion(db: DB, user: Actor, e: Locked):
    return service.change(db, e, user.id, "request-completion")


@router.post("/{engagement_id}/confirm-completion", response_model=Agreement)
def confirm_completion(db: DB, user: Actor, e: Locked):
    return service.change(db, e, user.id, "confirm-completion")


@router.post("/{engagement_id}/dispute", response_model=Agreement)
def dispute(db: DB, user: Actor, e: Locked, data: DisputeInput):
    return service.change(db, e, user.id, "dispute", data)


@router.post("/{engagement_id}/verify-arrival", response_model=Agreement)
def arrival(db: DB, user: Actor, e: Locked, data: Arrival):
    return service.change(db, e, user.id, "start-work", data)


@router.get("/{engagement_id}/settlement-preview")
def preview(
    db: DB, user: Actor, e: Locked, action: Literal["cancel", "pro-rata-settle"]
):
    return execution.preview(db, e, user.id, action)


@router.post("/{engagement_id}/cancel", response_model=Agreement)
def cancel(db: DB, user: Actor, e: Locked, policy: str | None = None):
    return execution.settle(db, e, user.id, "cancel", policy)


@router.post("/{engagement_id}/report-no-show", response_model=Agreement)
def absent(db: DB, user: Actor, e: Locked):
    return execution.settle(db, e, user.id, "report-no-show")


@router.post("/{engagement_id}/pro-rata-settle", response_model=Agreement)
def settle(db: DB, user: Actor, e: Locked, verified_days: int | None = None):
    return execution.settle(
        db, e, user.id, "pro-rata-settle", expected_days=verified_days
    )


@router.get("/{engagement_id}/attendance")
def attendance(db: DB, user: Actor, engagement_id: int):
    return execution.attendance(db, service.participant(db, engagement_id, user.id))


@router.post("/{engagement_id}/attendance/check-in")
def check_in(db: DB, user: Actor, e: Locked, data: CheckIn | None = None):
    return execution.check_in(db, e, user.id, data)


@router.post("/{engagement_id}/attendance/{log_id}/verify")
def verify_day(db: DB, user: Actor, e: Locked, log_id: int):
    return execution.verify_day(db, e, user.id, log_id)


@router.post("/{engagement_id}/safety-report", response_model=Agreement)
def safety(db: DB, user: Actor, e: Locked, data: Safety = Safety()):
    return execution.safety(db, e, user.id, data)
