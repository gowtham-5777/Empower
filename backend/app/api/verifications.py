from datetime import date, datetime, UTC
from io import BytesIO
from typing import Literal
from fastapi import APIRouter, Form, UploadFile, HTTPException, Depends, Response
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from app.services.activity_service import submission
from app.api.jobs import DB
from app.services import kyc_service as kyc
from app.models import WorkerProfile, EmployerProfile
from app.core.rate_limit import limiter
from fastapi import Request
from app.core.dependencies import get_current_user
from app.core.config import get_settings
from app.models import VerificationDocument as Doc, Notification
from app.models.enums import Workspace, DocType
from app.services.storage_service import (
    storage,
    MIME,
    LIMIT,
    validate_and_optimize_upload,
    UnreadableImage,
)

router = APIRouter(prefix="/api/verifications", tags=["verification"])


@router.get("/{doc_id}/file")
def proof(
    doc_id: int,
    db: DB,
    kind: Literal["document", "selfie"] = "document",
    user=Depends(get_current_user),
):
    doc = db.get(Doc, doc_id)
    if not doc:
        raise HTTPException(404, "Proof unavailable")
    if doc.user_id != user.id and not user.is_admin:
        raise HTTPException(403, "Private proof")
    key = doc.storage_key if kind == "document" else doc.selfie_storage_key
    backend = doc.storage_backend
    if not key and kind == "document" and not doc.auto_verdict:
        key, backend = doc.file_url, "local"
    ext = (key or "").split(".")[-1]
    if ext not in MIME:
        raise HTTPException(404, "Proof unavailable")
    data = storage(db, backend).read(key)
    stream = BytesIO(data)
    return StreamingResponse(
        iter(lambda: stream.read(65536), b""),
        media_type=MIME[ext],
        headers={
            "Cache-Control": "private, no-store",
            "Content-Disposition": f'inline; filename="{kind}.{ext}"',
            "Content-Security-Policy": "sandbox; default-src 'none'",
        },
    )


def process(upload):
    return validate_and_optimize_upload(
        upload.file.read(LIMIT + 1), upload.filename, upload.content_type
    )


@router.post("/submit", status_code=201)
@limiter.limit("12/minute")
def submit(
    request: Request,
    response: Response,
    db: DB,
    document_file: UploadFile,
    target_profile_type: Workspace = Form(),
    doc_type: DocType = Form(),
    document_number: str = Form(),
    holder_name: str = Form(""),
    holder_dob: date | None = Form(None),
    expiry_date: date | None = Form(None),
    license_class: str = Form(""),
    selfie_file: UploadFile | None = None,
    user=Depends(get_current_user),
):
    response.headers["Cache-Control"] = "no-store"
    worker = target_profile_type == "WORKER"
    model = WorkerProfile if worker else EmployerProfile
    profile = db.scalar(
        select(model)
        .filter_by(user_id=user.id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if not profile or not profile.onboarding_completed:
        raise HTTPException(403, "Complete onboarding first.")
    org = not worker and profile.employer_type == "ORGANIZATION"
    allowed = {"PAN", "DRIVING_LICENSE", "VOTER_ID"}
    if worker:
        allowed.update({"STUDENT_ID", "AADHAAR_OKYC", "PASSPORT"})
    if org:
        allowed = {"GSTIN", "TRADE_LICENSE"}
    if doc_type not in allowed or len(holder_name) > 160 or len(document_number) > 100:
        raise HTTPException(
            400, "Check the proof type and field lengths for your profile."
        )
    fingerprint, mask, valid = kyc.identity(doc_type, document_number, org)
    del document_number
    private = doc_type == "AADHAAR_OKYC"
    license_class = license_class.strip().upper()
    doc = Doc(
        user_id=user.id,
        target_workspace=target_profile_type,
        doc_type=doc_type,
        document_fingerprint=fingerprint,
        document_number_masked=mask,
        doc_number_masked=mask,
        holder_name_submitted=None if private else holder_name.strip(),
        holder_dob=holder_dob,
        license_class=(
            license_class
            if doc_type == "DRIVING_LICENSE" and license_class in kyc.CLASSES
            else None
        ),
        expiry_date=expiry_date,
        file_url="private://proof",
        storage_backend=get_settings().storage_backend,
    )
    # Record a failed check for corrupt photos, without retaining either file.
    corrupt = False
    try:
        image = process(document_file)
    except UnreadableImage:
        corrupt = True
        image = (None, None, {"corrupt": True})
    try:
        selfie = process(selfie_file) if selfie_file and not corrupt else None
    except UnreadableImage:
        corrupt = True
        selfie = (None, None, {"corrupt": True})
    if selfie and selfie[1] == "pdf":
        raise HTTPException(400, "Choose an image for your selfie.")
    expected = (
        profile.full_name
        if worker
        else profile.business_name if org else profile.display_name
    )
    kyc.provider().assess(
        doc,
        valid,
        kyc.duplicate(db, doc),
        expected,
        holder_name,
        image[2],
        selfie and selfie[2],
    )
    adapter = storage(db, doc.storage_backend)
    try:
        if not private and not corrupt:
            doc.storage_key = adapter.save(*image[:2], document_file.filename)
            if selfie:
                doc.selfie_storage_key = adapter.save(*selfie[:2], selfie_file.filename)
        if doc.status == "APPROVED":
            doc.verified_at = datetime.now(UTC)
            profile.verification_status = "VERIFIED"
        elif profile.verification_status != "VERIFIED":
            profile.verification_status = doc.status
        db.add_all(
            [
                doc,
                Notification(
                    user_id=user.id,
                    title=f"{target_profile_type} verification {doc.status}",
                    body=doc.reviewer_notes or "Your profile is verified.",
                    link_path=f"/{target_profile_type.lower()}/verification",
                ),
            ]
        )
        from app.services.trust_service import recalculate_trust
        recalculate_trust(db,profile.user_id,"worker" if profile.__tablename__=="worker_profiles" else "employer")
        submission(db,doc)
        db.commit()
    except Exception:
        db.rollback()
        if doc.storage_backend != "db":
            for key in (doc.storage_key, doc.selfie_storage_key):
                if key:
                    adapter.delete(key)
        raise
    if corrupt:
        response.status_code = 400
        return dict(kyc.serialize(doc), detail=doc.reviewer_notes)
    return kyc.serialize(doc)


@router.get("/my")
def history(response: Response, db: DB, user=Depends(get_current_user)):
    response.headers["Cache-Control"] = "no-store"
    return [
        kyc.serialize(doc)
        for doc in db.scalars(
            select(Doc).filter_by(user_id=user.id).order_by(Doc.id.desc())
        )
    ]
