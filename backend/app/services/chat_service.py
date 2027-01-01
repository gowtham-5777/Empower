from app.services.activity_service import track
from app.models import (
    Application,
    Conversation,
    EmployerProfile,
    Engagement,
    Job,
    Message,
    Notification,
    WorkerProfile,
)
from app.services.application_service import ACTIVE
from app.services.job_service import get_job
from fastapi import HTTPException
from sqlalchemy import or_, select


def eligible(db, job_id, wid):
    pair = dict(job_id=job_id, worker_id=wid)
    if not (
        db.scalar(
            select(Application.id)
            .filter_by(**pair)
            .where(Application.status.in_(ACTIVE))
        )
        or db.scalar(
            select(Engagement.id)
            .filter_by(**pair)
            .where(Engagement.status != "CANCELLED")
        )
    ):
        raise HTTPException(403, "Active application or agreement required")


def open_thread(db, uid, data):
    job = get_job(db, data.job_id, lock=True)
    if (
        uid not in (job.employer_id, data.worker_id)
        or data.worker_id == job.employer_id
        or data.employer_id not in (None, job.employer_id)
    ):
        raise HTTPException(403, "Invalid participants")
    eligible(db, job.id, data.worker_id)
    pair = dict(job_id=job.id, worker_id=data.worker_id, employer_id=job.employer_id)
    c = db.scalar(select(Conversation).filter_by(**pair))
    if not c:
        c = Conversation(**pair)
        db.add(c)
        db.commit()
    return {"id": c.id}


def threads(db, uid, role):
    c = Conversation
    worker = c.worker_id == uid
    employer = c.employer_id == uid
    last = (
        select(Message.id)
        .where(Message.conversation_id == c.id)
        .order_by(Message.id.desc())
        .limit(1)
        .correlate(c)
        .scalar_subquery()
    )
    stmt = (
        select(
            c, Job.title, WorkerProfile.full_name, EmployerProfile.display_name, Message
        )
        .join(Job, Job.id == c.job_id)
        .join(WorkerProfile, WorkerProfile.user_id == c.worker_id)
        .join(EmployerProfile, EmployerProfile.user_id == c.employer_id)
        .outerjoin(Message, Message.id == last)
        .where(
            {"worker": worker, "employer": employer, None: or_(worker, employer)}[role]
        )
    )
    rows = [
        dict(
            id=t.id,
            job_id=t.job_id,
            job_title=title,
            counterpart_name=en if uid == t.worker_id else wn,
            last_message=m.body[:120] if m else "",
            timestamp=m.created_at if m else t.created_at,
        )
        for t, title, wn, en, m in db.execute(stmt)
    ]
    return sorted(rows, key=lambda r: r["timestamp"], reverse=True)


def member(db, cid, uid):
    c = db.get(Conversation, cid)
    if not c:
        raise HTTPException(404, "Thread not found")
    if uid not in (c.worker_id, c.employer_id):
        raise HTTPException(403, "Participants only")
    return c


def send(db, c, uid, body):
    eligible(db, c.job_id, c.worker_id)
    import re
    from app.models import EscrowRecord

    m = Message(conversation_id=c.id, sender_id=uid, body=body)
    if re.search(
        r"(?<!\d)(?:\+?91[ -]?)?[6-9](?:[ -]?\d){9}(?!\d)|@(?:ybl|okaxis|okhdfcbank|okicici|oksbi|paytm|upi)\b",
        body,
        re.I,
    ):
        protected = db.scalar(
            select(Engagement.id)
            .outerjoin(EscrowRecord)
            .where(
                Engagement.job_id == c.job_id,
                Engagement.worker_id == c.worker_id,
                or_(
                    Engagement.status == "COMPLETED",
                    EscrowRecord.status.in_(
                        ("FUNDS_HELD", "WORK_STARTED", "COMPLETION_REQUESTED")
                    ),
                ),
            )
        )
        if not protected:
            track(
                db,
                uid,
                "WORKER" if uid == c.worker_id else "EMPLOYER",
                "CHAT",
                "CHAT_LEAKAGE_WARNING",
                "conversation",
                c.id,
                "Displayed a pre-escrow payment warning.",
            )
            m.safety_warning = "Off-platform payments void escrow protection. Keep payments on EMPOWER."
    worker = uid == c.employer_id
    role = "worker" if worker else "employer"
    db.add_all(
        [
            m,
            Notification(
                user_id=c.worker_id if worker else c.employer_id,
                title="New message",
                body=body[:120],
                link_path=f"/{role}/messages?thread={c.id}",
            ),
        ]
    )
    db.commit()
    return m
