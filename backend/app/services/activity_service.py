"""Activity records share the caller's transaction. Never pass request bodies."""

import re
from ipaddress import ip_address
from app.models import PlatformEvent, User

PRIVATE = (
    "password",
    "token",
    "jwt",
    "cookie",
    "secret",
    "otp",
    "pin",
    "aadhaar",
    "documentnumber",
    "razorpaysignature",
    "authorization",
)


def clean(value):
    if isinstance(value, dict):
        return {
            k: clean(v)
            for k, v in value.items()
            if not any(
                word in re.sub("[^a-z0-9]", "", str(k).lower()) for word in PRIVATE
            )
        }
    if isinstance(value, (list, tuple)):
        return [clean(v) for v in value]
    return value


def record_platform_event(
    db,
    *,
    actor=None,
    actor_email=None,
    actor_role_context=None,
    event_category,
    event_type,
    summary,
    entity_type=None,
    entity_id=None,
    request=None,
    metadata=None,
):
    if request is None:
        request = db.info.get("request")
    ip = agent = None
    if request is not None:
        forwarded = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
        host = request.client.host if request.client else None
        try:
            ip = str(ip_address(forwarded))
        except ValueError:
            ip = host[:64] if host else None
        agent = request.headers.get("user-agent", "")[:255] or None
    if actor and not actor_role_context:
        if actor.is_admin:
            actor_role_context = "ADMIN"
        elif bool(actor.worker_profile) != bool(actor.employer_profile):
            actor_role_context = "WORKER" if actor.worker_profile else "EMPLOYER"
    row = PlatformEvent(
        actor_user_id=actor.id if actor else None,
        actor_email=actor_email or (actor.email if actor else None),
        actor_role_context=actor_role_context,
        event_category=event_category,
        event_type=event_type,
        summary=summary[:500],
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id is not None else None,
        ip_address=ip,
        user_agent=agent,
        metadata_json=clean(metadata),
    )
    db.add(row)
    return row


def track(db, uid, role, category, event_name, entity, key, summary, **context):
    return record_platform_event(
        db,
        actor=db.get(User, uid),
        actor_role_context=role,
        event_category=category,
        event_type=event_name,
        entity_type=entity,
        entity_id=key,
        summary=summary,
        metadata=context,
    )


def execution(db, e, uid, category, action, summary, **context):
    track(
        db,
        uid,
        "WORKER" if uid == e.worker_id else "EMPLOYER",
        category,
        action,
        "engagement",
        e.id,
        summary,
        **context,
    )


def submission(db, doc):
    db.flush()

    def log(action, summary):
        track(
            db,
            doc.user_id,
            doc.target_workspace.upper(),
            "KYC",
            action,
            "verification_document",
            doc.id,
            summary,
            score=doc.auto_score,
        )

    log("KYC_SUBMITTED", "Submitted proof for verification.")
    if doc.auto_verdict:
        log(
            "KYC_" + doc.auto_verdict,
            {
                "AUTO_VERIFIED": "Proof passed automated checks.",
                "AUTO_REJECTED": "Proof failed automated checks.",
                "MANUAL_REVIEW": "Proof flagged for manual review.",
            }[doc.auto_verdict],
        )
