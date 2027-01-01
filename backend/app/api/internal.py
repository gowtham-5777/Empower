import hmac
from fastapi import APIRouter, Header, HTTPException
from app.api.engagements import DB
from app.core.config import get_settings
from app.services.activity_service import record_platform_event
from app.services.lifecycle_service import run_lifecycle_sweeps

router = APIRouter(prefix="/api/internal")


@router.post("/lifecycle-sweeps")
def sweep(db: DB, x_cron_secret: str = Header(default="")):
    key = get_settings().cron_secret_key
    if not key or not key.strip():
        raise HTTPException(503, "Scheduled sweeps disabled")
    if not hmac.compare_digest(key.encode(), x_cron_secret.encode()):
        raise HTTPException(401, "Invalid scheduler credentials")
    counts = run_lifecycle_sweeps(db)
    record_platform_event(
        db,
        actor_role_context="SYSTEM",
        event_category="SYSTEM",
        event_type="LIFECYCLE_SWEEP_RUN",
        summary="Ran scheduled lifecycle sweeps.",
        metadata=counts,
    )
    db.commit()
    return counts
