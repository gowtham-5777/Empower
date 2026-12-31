from app.api.engagements import DB, Actor, Locked
from app.schemas.escrow import Audit, EscrowSummary, Order, Payment
from app.services import escrow_service as service
from app.services.engagement_service import participant
from fastapi import APIRouter

router = APIRouter(
    prefix="/api/engagements/{engagement_id}/escrow", tags=["Sandbox escrow"]
)


@router.post("/create-order", response_model=Order)
def create_order(e: Locked, db: DB, user: Actor):
    return service.create_order(db, e, user.id)


@router.post("/verify-payment", response_model=EscrowSummary)
def verify_payment(e: Locked, db: DB, user: Actor, data: Payment):
    return service.verify(db, e, user.id, data)


@router.get("", response_model=Audit)
def audit(engagement_id: int, db: DB, user: Actor):
    return service.audit(db, participant(db, engagement_id, user.id))
