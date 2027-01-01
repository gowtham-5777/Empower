import sqlalchemy as sa
from datetime import datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, Created
from app.models.enums import DisputeStatus, ResolutionType
from app.models.types import Json, enum_type


class Dispute(Created, Base):
    __tablename__ = "disputes"
    priority: Mapped[str] = mapped_column(sa.String(), server_default="NORMAL", default='NORMAL')
    is_safety_incident: Mapped[bool] = mapped_column(sa.Boolean(), server_default="false", default=False)
    __table_args__ = (
        CheckConstraint("worker_payout_pct BETWEEN 0 AND 100", name="payout_range"),
        CheckConstraint("status != 'RESOLVED' OR (resolution_type IS NOT NULL AND resolved_by IS NOT NULL AND resolved_at IS NOT NULL AND worker_payout_pct IS NOT NULL)", name="resolution_required"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    engagement_id: Mapped[int] = mapped_column(ForeignKey("engagements.id"), index=True)
    raised_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    reason_category: Mapped[str] = mapped_column(String(80))
    description: Mapped[str] = mapped_column(Text)
    evidence_urls: Mapped[list] = mapped_column(Json, default=list)
    counter_statement: Mapped[str | None] = mapped_column(Text)
    counter_evidence_urls: Mapped[list] = mapped_column(Json, default=list)
    status: Mapped[DisputeStatus] = mapped_column(enum_type(DisputeStatus), default=DisputeStatus.OPEN, index=True)
    resolution_type: Mapped[ResolutionType | None] = mapped_column(enum_type(ResolutionType))
    worker_payout_pct: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    resolved_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    admin_notes: Mapped[str | None] = mapped_column(Text)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
