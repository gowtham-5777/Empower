import csv
from io import StringIO
from datetime import UTC, datetime, time
from decimal import Decimal, ROUND_HALF_UP
from fastapi import HTTPException
from sqlalchemy import select, func, or_
from app.services.activity_service import track
from app.models import (
    PlatformEvent,
    Locality,
    JobCategory,
    AdminAuditLog,
    Application,
    City,
    Conversation,
    Dispute,
    EmployerProfile,
    Engagement,
    EscrowRecord,
    Job,
    LedgerEntry,
    Message,
    Notification,
    User,
    VerificationDocument,
    WorkerProfile,
)
from app.models.enums import (
    AccountBucket as B,
    EntryType,
    DisputeStatus as D,
    EngagementStatus as E,
    EscrowStatus as S,
    ResolutionType,
    Workspace,
    DocumentStatus,
    VerificationStatus,
    JobStatus,
    EmployerType,
)
from app.services.engagement_service import participant, notify, require
from app.services.escrow_service import post_entries, audit
from app.schemas.engagement import NOTICE
from app.services.kyc_service import serialize


def locked(db, model, key):
    row = db.get(model, key, with_for_update=True, populate_existing=True)
    if not row:
        raise HTTPException(404, "Record not found")
    return row


def respond(db, user, key, data):
    d = locked(db, Dispute, key)
    e = participant(db, d.engagement_id, user.id, lock=True)
    require(d.status in (D.OPEN, D.UNDER_REVIEW) and e.status == E.DISPUTED)
    original = user.id == d.raised_by_id
    field = "description" if original else "counter_statement"
    links = "evidence_urls" if original else "counter_evidence_urls"
    if data.statement:
        previous = getattr(d, field)
        setattr(
            d, field, f"{previous}\n\n{data.statement}" if previous else data.statement
        )
    setattr(
        d, links, [*getattr(d, links), *data.model_dump(mode="json")["evidence_urls"]]
    )
    notify(db, e, user.id, "New dispute response")
    track(
        db,
        user.id,
        "WORKER" if user.id == e.worker_id else "EMPLOYER",
        "DISPUTE",
        "DISPUTE_RESPONSE",
        "dispute",
        key,
        "Added a dispute response.",
    )
    db.commit()
    return {"id": key, "status": d.status}


def record(db, admin, action, target, key, details):
    db.add(
        AdminAuditLog(
            admin_id=admin.id,
            action_type=action,
            target_entity=target,
            target_id=key,
            metadata_json=details,
        )
    )
    if action == "LIFECYCLE_SWEEPS":
        track(
            db,
            admin.id,
            "ADMIN",
            "ADMIN",
            "LIFECYCLE_SWEEP_RUN",
            None,
            None,
            "Ran lifecycle sweeps.",
            **details,
        )
    else:
        safe = {
            k: v
            for k, v in details.items()
            if k in ("status", "resolution", "is_active", "action", "decision")
        }
        track(
            db,
            admin.id,
            "ADMIN",
            "ADMIN",
            action,
            "verification_document" if target == "verification" else target,
            key,
            {
                "VERIFICATION_REVIEW": "Reviewed verification proof.",
                "USER_STATUS": "Changed account status.",
                "DISPUTE_RESOLVED": "Resolved a dispute.",
                "JOB_MODERATED": "Moderated a job.",
            }[action],
            **safe,
        )
    db.commit()
    return dict(id=key, **details)


def page(db, stmt, paging, serialize):
    number, limit = paging
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery()))
    rows = db.execute(stmt.offset((number - 1) * limit).limit(limit))
    return dict(
        page=number, limit=limit, total=total, items=[serialize(*row) for row in rows]
    )


def overview(db):
    def count(model, **filters):
        return (
            select(func.count())
            .select_from(model)
            .filter_by(**filters)
            .scalar_subquery()
        )

    # Fetch all dashboard totals in one round trip without multiplying joined rows.
    totals = db.execute(
        select(
            count(User).label("total"),
            count(User, is_active=True).label("active"),
            count(WorkerProfile, onboarding_completed=True).label("workers"),
            count(EmployerProfile, employer_type=EmployerType.INDIVIDUAL).label(
                "individual"
            ),
            count(EmployerProfile, employer_type=EmployerType.ORGANIZATION).label(
                "organization"
            ),
            count(Job, status=JobStatus.OPEN).label("open_jobs"),
            count(Job, status=JobStatus.FILLED).label("filled_jobs"),
            count(Application).label("applications"),
            count(Engagement, status=E.ACTIVE).label("active_engagements"),
            count(Engagement, status=E.COMPLETED).label("completed_engagements"),
            count(VerificationDocument, status=DocumentStatus.PENDING).label("pending"),
            (
                count(Dispute, status=D.OPEN) + count(Dispute, status=D.UNDER_REVIEW)
            ).label("disputes"),
        )
    ).one()
    cities = (
        db.execute(
            select(City.id, City.name, func.count(Job.id).label("jobs"))
            .outerjoin(Job)
            .group_by(City.id, City.name)
            .order_by(City.id)
        )
        .mappings()
        .all()
    )
    balances = {
        (b, t): amount
        for b, t, amount in db.execute(
            select(
                LedgerEntry.account_bucket,
                LedgerEntry.entry_type,
                func.sum(LedgerEntry.amount),
            ).group_by(LedgerEntry.account_bucket, LedgerEntry.entry_type)
        )
    }

    def credit(bucket):
        return balances.get((bucket, EntryType.CREDIT), 0)

    return dict(
        users=dict(
            total=totals.total,
            active=totals.active,
            suspended=totals.total - totals.active,
            workers_onboarded=totals.workers,
            individual_employers=totals.individual,
            organization_employers=totals.organization,
        ),
        marketplace=dict(
            open_jobs=totals.open_jobs,
            filled_jobs=totals.filled_jobs,
            total_applications=totals.applications,
            active_engagements=totals.active_engagements,
            completed_engagements=totals.completed_engagements,
        ),
        cities=cities,
        trust=dict(
            pending_verifications=totals.pending,
            open_disputes=totals.disputes,
        ),
        escrow=dict(
            held=credit(B.ESCROW_HOLD)
            - balances.get((B.ESCROW_HOLD, EntryType.DEBIT), 0),
            released=credit(B.WORKER_PAYOUT),
            refunded=credit(B.EMPLOYER_SANDBOX),
            fees=credit(B.PLATFORM_FEE),
        ),
        mode="SANDBOX_AGGREGATE",
        legal_notice=NOTICE,
    )


def verifications(db, paging, status, profile_type):
    v = VerificationDocument
    stmt = select(v, User).join(User, User.id == v.user_id).order_by(v.id.desc())
    if status:
        stmt = stmt.where(v.status == status)
    if profile_type:
        stmt = stmt.where(v.target_workspace == profile_type)

    def item(doc, u):
        worker = doc.target_workspace == Workspace.WORKER
        p = u.worker_profile if worker else u.employer_profile
        return dict(
            serialize(doc),
            user_id=doc.user_id,
            holder_name_submitted=doc.holder_name_submitted,
            holder_dob=doc.holder_dob,
            profile_type=doc.target_workspace,
            applicant_role="WORKER" if worker else p.employer_type,
            email=u.email,
            name=p.full_name if worker else p.business_name or p.display_name,
            city=db.get(City, p.city_id).name,
        )

    return page(db, stmt, paging, item)


def review(db, admin, key, data):
    doc = locked(db, VerificationDocument, key)
    require(doc.status == DocumentStatus.PENDING)
    model = (
        WorkerProfile if doc.target_workspace == Workspace.WORKER else EmployerProfile
    )
    p = db.scalar(select(model).filter_by(user_id=doc.user_id).with_for_update())
    require(p)
    approve = data.decision == "APPROVE"
    if approve:
        if doc.expiry_date and doc.expiry_date <= datetime.now(UTC).date():
            raise HTTPException(409, "This document has expired.")
        if model == EmployerProfile and (p.employer_type == "ORGANIZATION") != (
            doc.doc_type in ("GSTIN", "TRADE_LICENSE", "SHOP_EST_LICENSE", "TRADE_CERT")
        ):
            raise HTTPException(409, "Proof does not match current employer type.")
        doc.verified_at = datetime.now(UTC)
    doc.status = DocumentStatus.APPROVED if approve else DocumentStatus.REJECTED
    doc.reviewed_by = admin.id
    doc.reviewer_notes = data.reviewer_notes
    p.verification_status = (
        VerificationStatus.VERIFIED if approve else VerificationStatus.REJECTED
    )
    from app.services.trust_service import recalculate_trust

    recalculate_trust(db, doc.user_id, doc.target_workspace.lower())
    db.add(
        Notification(
            user_id=doc.user_id,
            title=f"{doc.target_workspace} verification {doc.status}",
            body=data.reviewer_notes or "Your profile is verified.",
            link_path=f"/{doc.target_workspace.lower()}/dashboard",
        )
    )
    return record(
        db,
        admin,
        "VERIFICATION_REVIEW",
        "verification",
        key,
        dict(status=doc.status, **data.model_dump()),
    )


MODES = {
    "FULL_RELEASE": ResolutionType.RELEASE_WORKER,
    "FULL_REFUND": ResolutionType.REFUND_EMPLOYER,
    "PARTIAL_SPLIT": ResolutionType.PARTIAL_SPLIT,
}


def dossier(db, d):
    if not d:
        raise HTTPException(404, "Dispute not found")
    e = db.get(Engagement, d.engagement_id)
    messages = db.scalars(
        select(Message)
        .join(Conversation)
        .where(
            Conversation.job_id == e.job_id,
            Conversation.worker_id == e.worker_id,
            Conversation.employer_id == e.employer_id,
        )
        .order_by(Message.created_at.desc(), Message.id.desc())
        .limit(30)
    ).all()

    def party(p, name):
        return dict(
            user_id=p.user_id,
            name=name,
            avg_rating=p.avg_rating,
            total_reviews=p.total_reviews,
            verification_status=p.verification_status,
            city=db.get(City, p.city_id).name,
        )

    w = db.get(User, e.worker_id).worker_profile
    org = db.get(User, e.employer_id).employer_profile
    return {
        **vars(d),
        "resolution_type": next(
            (k for k, v in MODES.items() if v == d.resolution_type), None
        ),
        "engagement": {k: v for k, v in vars(e).items() if k != "start_otp_code"},
        "escrow": (
            dict(audit(db, e), legal_notice=NOTICE)
            if db.scalar(select(EscrowRecord.id).filter_by(engagement_id=e.id))
            else None
        ),
        "worker": party(w, w.full_name),
        "employer": party(org, org.business_name or org.display_name),
        "messages": messages[::-1],
    }


def resolve(db, admin, key, data):
    d = locked(db, Dispute, key)
    require(d.status in (D.OPEN, D.UNDER_REVIEW))
    e = locked(db, Engagement, d.engagement_id)
    s = db.scalar(select(EscrowRecord).filter_by(engagement_id=e.id).with_for_update())
    if d.is_safety_incident and (not s or s.status == S.INITIATED):
        require(e.status == E.DISPUTED and data.resolution_type == "FULL_REFUND")
        from app.services.application_service import release_engagement_seat

        e.status = "CANCELLED"
        release_engagement_seat(db, e.job_id)
        d.status, d.resolution_type, d.worker_payout_pct = (
            D.RESOLVED,
            MODES[data.resolution_type],
            0,
        )
        d.admin_notes, d.resolved_by, d.resolved_at = (
            data.admin_notes,
            admin.id,
            datetime.now(UTC),
        )
        for uid in (e.worker_id, e.employer_id):
            notify(db, e, uid, "Unfunded agreement closed for safety")
        return record(
            db,
            admin,
            "DISPUTE_RESOLVED",
            "dispute",
            key,
            dict(status=d.status, **data.model_dump()),
        )
    require(e.status == E.DISPUTED and s and s.status == S.DISPUTED)
    pct = data.worker_payout_pct

    def share(amount):
        paise = int(amount * 100)
        return (Decimal(paise) * pct / 100).quantize(
            Decimal(1), rounding=ROUND_HALF_UP
        ) / 100

    award = share(s.gross_amount)
    fee = share(s.platform_fee_amount)
    worker = award - fee
    refund = s.gross_amount - award
    post_entries(
        db,
        s,
        "Resolution",
        B.ESCROW_HOLD,
        {B.WORKER_PAYOUT: worker, B.PLATFORM_FEE: fee, B.EMPLOYER_SANDBOX: refund},
    )
    s.status = S.RELEASED if pct else S.REFUNDED
    e.status = E.COMPLETED if pct else E.CANCELLED
    from app.services.trust_service import recalculate_trust

    recalculate_trust(db, e.worker_id)
    d.status = D.RESOLVED
    d.resolution_type = MODES[data.resolution_type]
    d.worker_payout_pct = pct
    d.admin_notes = data.admin_notes
    d.resolved_by = admin.id
    d.resolved_at = datetime.now(UTC)
    for role, uid in (("worker", e.worker_id), ("employer", e.employer_id)):
        db.add(
            Notification(
                user_id=uid,
                title=f"Sandbox dispute resolved: {data.resolution_type}",
                body=f"Worker INR {worker:.2f}, employer refund INR {refund:.2f}, platform fee INR {fee:.2f}. {data.admin_notes}",
                link_path=f"/{role}/engagements",
            )
        )
    return record(
        db,
        admin,
        "DISPUTE_RESOLVED",
        "dispute",
        key,
        dict(
            **data.model_dump(),
            status=d.status,
            worker_amount=f"{worker:.2f}",
            employer_refund=f"{refund:.2f}",
            fee_amount=f"{fee:.2f}",
            mode=s.mode,
            legal_notice=NOTICE,
        ),
    )


def users(db, paging, q, status):
    stmt = (
        select(User, WorkerProfile, EmployerProfile)
        .outerjoin(User.worker_profile)
        .outerjoin(User.employer_profile)
        .order_by(User.id.desc())
    )
    if q:
        stmt = stmt.where(
            or_(
                *(
                    col.icontains(q, autoescape=True)
                    for col in (
                        User.email,
                        WorkerProfile.full_name,
                        EmployerProfile.display_name,
                        EmployerProfile.business_name,
                    )
                )
            )
        )
    if status:
        stmt = stmt.where(User.is_active == (status == "active"))

    def item(u, w, p):
        return dict(
            id=u.id,
            email=u.email,
            is_active=u.is_active,
            is_admin=u.is_admin,
            worker=w.full_name if w else None,
            employer=(p.business_name or p.display_name) if p else None,
            employer_type=p.employer_type if p else None,
        )

    return page(db, stmt, paging, item)


def change_status(db, admin, key, data):
    if not data.is_active and key == admin.id:
        raise HTTPException(400, "Cannot suspend yourself")
    u = locked(db, User, key)
    if u.email == "pilot-showcase@empower.internal":
        raise HTTPException(400, "The pilot publisher is locked")
    u.is_active = data.is_active
    if not u.is_active:
        u.token_version += 1
    return record(db, admin, "USER_STATUS", "user", key, data.model_dump())


def jobs(db, paging, q, status, city_id):
    stmt = (
        select(Job, City.name, User.email)
        .join(City, City.id == Job.city_id)
        .join(User, User.id == Job.employer_id)
        .order_by(Job.id.desc())
    )
    if q:
        stmt = stmt.where(
            or_(
                Job.title.icontains(q, autoescape=True),
                Job.description.icontains(q, autoescape=True),
            )
        )
    if status:
        stmt = stmt.where(Job.status == status)
    if city_id:
        stmt = stmt.where(Job.city_id == city_id)
    return page(
        db,
        stmt,
        paging,
        lambda job, city, email: dict(vars(job), city=city, email=email),
    )


def moderate(db, admin, key, data):
    job = locked(db, Job, key)
    require(job.status != JobStatus.CANCELLED)
    job.status = JobStatus.CLOSED if data.action == "CLOSE" else JobStatus.CANCELLED
    db.add(
        Notification(
            user_id=job.employer_id,
            title=f"Job {job.status}",
            link_path="/employer/jobs",
            body=f"{job.title}: {data.reason}",
        )
    )
    return record(
        db,
        admin,
        "JOB_MODERATED",
        "job",
        key,
        dict(status=job.status, **data.model_dump()),
    )


def logs(db, paging, action, target_type):
    log = AdminAuditLog
    stmt = select(log, User.email).join(User).order_by(log.id.desc())
    if action:
        stmt = stmt.where(log.action_type == action)
    if target_type:
        stmt = stmt.where(log.target_entity == target_type)
    return page(
        db,
        stmt,
        paging,
        lambda row, email: dict(
            id=row.id,
            admin_id=row.admin_id,
            admin_email=email,
            action=row.action_type,
            target_type=row.target_entity,
            target_id=row.target_id,
            details_json=row.metadata_json,
            created_at=row.created_at,
        ),
    )


def activity_query(
    q="",
    user_id=None,
    email="",
    category="",
    event_type="",
    entity_type="",
    date_from=None,
    date_to=None,
):
    p = PlatformEvent
    stmt = select(p)
    if q:
        terms = [
            col.icontains(q, autoescape=True)
            for col in (p.actor_email, p.summary, p.event_type, p.entity_id)
        ]
        if q.isdecimal() and len(q) < 10:
            terms.append(p.actor_user_id == int(q))
        stmt = stmt.where(or_(*terms))
    if user_id is not None:
        stmt = stmt.where(p.actor_user_id == user_id)
    if email:
        stmt = stmt.where(p.actor_email.icontains(email, autoescape=True))
    if category:
        stmt = stmt.where(p.event_category.in_(category.upper().split(",")))
    if event_type:
        stmt = stmt.where(p.event_type == event_type.upper())
    if entity_type:
        stmt = stmt.where(p.entity_type == entity_type)
    if date_from:
        stmt = stmt.where(p.created_at >= datetime.combine(date_from, time.min, UTC))
    if date_to:
        stmt = stmt.where(p.created_at <= datetime.combine(date_to, time.max, UTC))
    return stmt.order_by(p.created_at.desc(), p.id.desc())


def event_data(row):
    data = {c.name: getattr(row, c.name) for c in PlatformEvent.__table__.columns}
    if row.created_at.tzinfo is None:
        data["created_at"] = row.created_at.replace(tzinfo=UTC)
    return data


def activity_csv(db, stmt):
    import json

    def cell(value):
        if isinstance(value, (list, dict)):
            return json.dumps(value, ensure_ascii=False)
        if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
            return "'" + value
        return value

    buf = StringIO()
    writer = csv.writer(buf)
    writer.writerow(PlatformEvent.__table__.columns.keys())
    yield buf.getvalue()
    for row in db.scalars(stmt.execution_options(yield_per=500)):
        buf.seek(0)
        buf.truncate()
        writer.writerow(map(cell, event_data(row).values()))
        yield buf.getvalue()


def inspector(db, uid):
    u = db.get(User, uid)
    if not u:
        raise HTTPException(404, "User not found")

    def fields(obj, names):
        return {k: getattr(obj, k) for k in names.split()}

    def profile(p, worker):
        if not p:
            return None
        result = fields(
            p, "verification_status avg_rating total_reviews behavioral_summary_json"
        )
        if worker:
            result.update(
                fields(
                    p,
                    "full_name trust_tier completion_rate_pct on_time_rate_pct no_show_count completed_engagements_count",
                )
            )
            result.update(
                city=db.get(City, p.city_id).name,
                locality=db.get(Locality, p.locality_id).name,
                categories=list(
                    db.scalars(
                        select(JobCategory.name).where(
                            JobCategory.id.in_(p.primary_category_ids)
                        )
                    )
                ),
            )
        else:
            result.update(fields(p, "business_name employer_type"))
        return result

    participant = or_(Engagement.worker_id == uid, Engagement.employer_id == uid)
    deals = select(Engagement).where(participant)
    counts = {}
    recent = {}
    for name, stmt, model, extra in [
        ("jobs", select(Job).filter_by(employer_id=uid), Job, "title"),
        (
            "applications",
            select(Application).filter_by(worker_id=uid),
            Application,
            "job_id",
        ),
        ("engagements", deals, Engagement, "job_id agreed_amount"),
        (
            "disputes",
            select(Dispute).join(Engagement).where(participant),
            Dispute,
            "engagement_id",
        ),
    ]:
        counts[name] = db.scalar(select(func.count()).select_from(stmt.subquery()))
        recent[name] = [
            fields(r, "id status " + extra)
            for r in db.scalars(stmt.order_by(model.id.desc()).limit(10))
        ]
    for name, states in dict(
        active=["ACTIVE", "COMPLETION_REQUESTED"],
        completed=["COMPLETED"],
        disputed=["DISPUTED"],
    ).items():
        counts[name + "_engagements"] = db.scalar(
            select(func.count())
            .select_from(Engagement)
            .where(participant, Engagement.status.in_(states))
        )

    def total(owner, bucket, entry):
        n = db.scalar(
            select(func.sum(LedgerEntry.amount))
            .select_from(LedgerEntry)
            .join(EscrowRecord)
            .join(Engagement)
            .where(
                owner == uid,
                LedgerEntry.account_bucket == bucket,
                LedgerEntry.entry_type == entry,
            )
        )
        return f"\u20b9{n or 0:,.2f}"

    docs = []
    for d in db.scalars(
        select(VerificationDocument)
        .filter_by(user_id=uid)
        .order_by(VerificationDocument.id.desc())
    ):
        info = serialize(d)
        info["preview_available"] = bool(info["document_url"])
        docs.append(info)
    return dict(
        account=fields(u, "id email phone is_active is_admin created_at token_version"),
        worker_profile=profile(u.worker_profile, True),
        employer_profile=profile(u.employer_profile, False),
        verification_documents=docs,
        counts=counts,
        recent=recent,
        escrow=dict(
            funded=total(Engagement.employer_id, B.EMPLOYER_SANDBOX, "DEBIT"),
            earned=total(Engagement.worker_id, B.WORKER_PAYOUT, "CREDIT"),
            refunded=total(Engagement.employer_id, B.EMPLOYER_SANDBOX, "CREDIT"),
        ),
        activity=[
            event_data(r) for r in db.scalars(activity_query(user_id=uid).limit(25))
        ],
    )
