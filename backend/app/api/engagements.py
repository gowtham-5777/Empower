from typing import Annotated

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
def start_work(db: DB, user: Actor, e: Locked):
    return service.change(db, e, user.id, "start-work")


@router.post("/{engagement_id}/request-completion", response_model=Agreement)
def request_completion(db: DB, user: Actor, e: Locked):
    return service.change(db, e, user.id, "request-completion")


@router.post("/{engagement_id}/confirm-completion", response_model=Agreement)
def confirm_completion(db: DB, user: Actor, e: Locked):
    return service.change(db, e, user.id, "confirm-completion")


@router.post("/{engagement_id}/dispute", response_model=Agreement)
def dispute(db: DB, user: Actor, e: Locked, data: DisputeInput):
    return service.change(db, e, user.id, "dispute", data)
