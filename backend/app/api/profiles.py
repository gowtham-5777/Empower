from app.services.activity_service import submission
from app.services.readiness import readiness
from app.services.storage_service import storage, validate_and_optimize_upload, MIME
from fastapi import Response
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.encoders import jsonable_encoder
from fastapi.responses import FileResponse
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.dependencies import get_current_user, require_employer_profile, require_worker_profile
from app.db.session import get_db
from app.models import City, EmployerProfile, JobCategory, Locality, User, VerificationDocument, WorkerProfile
from app.models.enums import DocType, EmployerType, VerificationStatus, Workspace
from app.schemas.profile import EmployerInput, WorkerInput

router = APIRouter(prefix="/api/profiles", tags=["onboarding"])
WORKER_DOCS = {DocType.DRIVING_LICENSE, DocType.PAN, DocType.VOTER_ID, DocType.STUDENT_ID, DocType.TRADE_CERT}
INDIVIDUAL_DOCS = {DocType.DRIVING_LICENSE, DocType.PAN, DocType.VOTER_ID}
BUSINESS_DOCS = {DocType.GSTIN, DocType.SHOP_EST_LICENSE, DocType.TRADE_CERT}
MAX_UPLOAD_BYTES = 5 * 1024 * 1024


def parse_payload(schema, data):
    try:
        return schema.model_validate_json(data)
    except ValidationError as exc:
        # Avoid returning submitted ID metadata in validation errors.
        errors = [{"loc": e["loc"], "msg": e["msg"], "type": e["type"]} for e in exc.errors()]
        raise HTTPException(422, errors)


def profile_response(profile):
    return jsonable_encoder({column.name: getattr(profile, column.name) for column in profile.__table__.columns})


async def store_upload(upload: UploadFile, adapter):
    contents = await upload.read(MAX_UPLOAD_BYTES + 1)
    await upload.close()
    if len(contents) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "Proof must be at most 5 MB")
    signatures = {
        "application/pdf": (b"%PDF-", ".pdf"),
        "image/png": (b"\x89PNG\r\n\x1a\n", ".png"),
        "image/jpeg": (b"\xff\xd8\xff", ".jpg"),
    }
    rule = signatures.get(upload.content_type)
    if not rule or not contents.startswith(rule[0]):
        raise HTTPException(422, "Upload a valid PDF, PNG or JPEG proof")
    if upload.content_type == "application/pdf":
        return adapter.save(contents,"pdf",upload.filename)
    data,ext,_=validate_and_optimize_upload(contents,upload.filename,upload.content_type)
    return adapter.save(data,ext,upload.filename)


async def save_profile(workspace, data, proof_file, create, user, db):
    model, schema = (WorkerProfile, WorkerInput) if workspace == Workspace.WORKER else (EmployerProfile, EmployerInput)
    payload = parse_payload(schema, data)
    # Serialize updates for one identity, including concurrent onboarding submissions.
    db.scalar(select(User).where(User.id == user.id).with_for_update())
    profile = db.scalar(select(model).where(model.user_id == user.id))
    if create and profile:
        raise HTTPException(409, "Profile already exists; use PUT to update")
    if not create and not profile:
        raise HTTPException(404, "Profile not found; complete onboarding first")
    city, locality = db.get(City, payload.city_id), db.get(Locality, payload.locality_id)
    if not city or not city.is_active or not locality or locality.city_id != city.id:
        raise HTTPException(422, "Choose a locality within the selected active city")
    allowed = WORKER_DOCS
    if workspace == Workspace.WORKER:
        ids = list(dict.fromkeys(payload.primary_category_ids))
        found = list(db.scalars(select(JobCategory.id).where(JobCategory.id.in_(ids))))
        if len(found) != len(ids):
            raise HTTPException(422, "Unknown job category")
        payload.primary_category_ids = ids
    else:
        allowed = BUSINESS_DOCS if payload.employer_type == EmployerType.ORGANIZATION else INDIVIDUAL_DOCS
    changed_tier = profile and workspace == Workspace.EMPLOYER and profile.employer_type != payload.employer_type
    needs_proof = create or changed_tier
    if needs_proof and (not payload.proof or not proof_file):
        raise HTTPException(422, "Proof metadata and upload are required for this onboarding track")
    if bool(payload.proof) != bool(proof_file):
        raise HTTPException(422, "Supply both proof metadata and a proof file")
    if payload.proof and payload.proof.doc_type not in allowed:
        raise HTTPException(422, "This proof type is not accepted for the selected track")
    stored_path = None
    try:
        if proof_file:
            adapter=storage(db,get_settings().storage_backend)
            stored_path = await store_upload(proof_file,adapter)
        values = payload.model_dump(exclude={"proof"})
        if not profile:
            profile = model(user_id=user.id, **values)
            db.add(profile)
        else:
            for key, value in values.items():
                setattr(profile, key, value)
        if stored_path:
            document = VerificationDocument(user_id=user.id, target_workspace=workspace,
                doc_type=payload.proof.doc_type, doc_number_masked=payload.proof.doc_number_masked,
                storage_backend=get_settings().storage_backend,storage_key=stored_path,file_url=stored_path)
            db.add(document)
            submission(db,document)
        # Updating identity data always requires re-verification.
        profile.verification_status = VerificationStatus.PENDING
        profile.onboarding_completed = True
        from app.services.trust_service import recalculate_trust
        recalculate_trust(db,profile.user_id,"worker" if profile.__tablename__=="worker_profiles" else "employer")
        db.commit()
    except Exception as exc:
        db.rollback()
        if stored_path and get_settings().storage_backend!="db":
            adapter.delete(stored_path)
        if isinstance(exc, IntegrityError):
            raise HTTPException(409, "Profile changed concurrently; refresh and try again")
        raise
    return profile_response(profile)


@router.post("/worker", status_code=201)
async def create_worker(data: Annotated[str, Form()], proof_file: Annotated[UploadFile | None, File()] = None,
                        user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return await save_profile(Workspace.WORKER, data, proof_file, True, user, db)


@router.put("/worker")
async def update_worker(data: Annotated[str, Form()], proof_file: Annotated[UploadFile | None, File()] = None,
                        user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return await save_profile(Workspace.WORKER, data, proof_file, False, user, db)


@router.get("/worker")
def read_worker(profile=Depends(require_worker_profile)):
    return profile_response(profile)


@router.get("/worker/readiness")
def worker_readiness(profile=Depends(require_worker_profile),db:Session=Depends(get_db)):
    return readiness(db,profile)


@router.post("/employer", status_code=201)
async def create_employer(data: Annotated[str, Form()], proof_file: Annotated[UploadFile | None, File()] = None,
                          user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return await save_profile(Workspace.EMPLOYER, data, proof_file, True, user, db)


@router.put("/employer")
async def update_employer(data: Annotated[str, Form()], proof_file: Annotated[UploadFile | None, File()] = None,
                          user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return await save_profile(Workspace.EMPLOYER, data, proof_file, False, user, db)


@router.get("/employer")
def read_employer(profile=Depends(require_employer_profile)):
    return profile_response(profile)


@router.get("/documents/{document_id}")
def read_document(document_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    document = db.get(VerificationDocument, document_id)
    if not document or (document.user_id != user.id and not user.is_admin):
        raise HTTPException(404, "Document not found")
    if document.storage_key:
        ext=document.storage_key.split(".")[-1]
        return Response(storage(db,document.storage_backend).read(document.storage_key),media_type=MIME[ext],
                        headers={"Content-Disposition":"attachment","Cache-Control":"no-store"})
    root = get_settings().upload_dir.resolve()
    path = (root / document.file_url).resolve()
    if path.parent != root or not path.is_file():
        raise HTTPException(404, "Document file unavailable")
    return FileResponse(path, filename="verification-proof" + path.suffix,
                        headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"})
