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
    status: Mapped[DocumentStatus] = mapped_column(enum_type(DocumentStatus), default=DocumentStatus.PENDING, index=True)
    reviewed_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    reviewer_notes: Mapped[str | None] = mapped_column(Text)
