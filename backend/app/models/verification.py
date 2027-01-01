from datetime import date, datetime
from sqlalchemy import Date, DateTime, Integer, LargeBinary
from app.models.types import Json
from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, Created
from app.models.enums import DocType, DocumentStatus, Workspace
from app.models.types import enum_type


class VerificationDocument(Created, Base):
    __tablename__ = "verification_documents"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    target_workspace: Mapped[Workspace] = mapped_column(enum_type(Workspace))
    doc_type: Mapped[DocType] = mapped_column(enum_type(DocType))
    doc_number_masked: Mapped[str] = mapped_column(String(30))
    file_url: Mapped[str] = mapped_column(String(500))
    status: Mapped[DocumentStatus] = mapped_column(
        enum_type(DocumentStatus), default=DocumentStatus.PENDING, index=True
    )
    reviewed_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    reviewer_notes: Mapped[str | None] = mapped_column(Text)
    document_number_masked: Mapped[str | None] = mapped_column(String(30))
    document_fingerprint: Mapped[str | None] = mapped_column(String(64), index=True)
    holder_name_submitted: Mapped[str | None] = mapped_column(String(160))
    holder_dob: Mapped[date | None] = mapped_column(Date)
    expiry_date: Mapped[date | None] = mapped_column(Date)
    license_class: Mapped[str | None] = mapped_column(String(20))
    selfie_storage_key: Mapped[str | None] = mapped_column(String(128))
    storage_backend: Mapped[str | None] = mapped_column(String(20), server_default="db")
    storage_key: Mapped[str | None] = mapped_column(String(128))
    kyc_provider: Mapped[str | None] = mapped_column(
        String(32), server_default="SANDBOX_ENGINE"
    )
    auto_score: Mapped[int | None] = mapped_column(Integer)
    auto_verdict: Mapped[str | None] = mapped_column(String(24))
    analysis_report_json: Mapped[dict | None] = mapped_column(Json)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class VerificationDocumentBlob(Created, Base):
    __tablename__ = "verification_document_blobs"
    id: Mapped[int] = mapped_column(primary_key=True)
    storage_key: Mapped[str] = mapped_column(String(128), unique=True)
    content_type: Mapped[str] = mapped_column(String(64))
    byte_size: Mapped[int]
    original_filename: Mapped[str] = mapped_column(String(255))
    data: Mapped[bytes] = mapped_column(LargeBinary)
