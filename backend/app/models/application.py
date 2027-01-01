import sqlalchemy as sa
from datetime import datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Text, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.enums import ApplicationStatus
from app.models.types import Json, Money, enum_type


class Application(Base):
    __tablename__ = "applications"
    is_standby: Mapped[bool] = mapped_column(sa.Boolean(), server_default="false", default=False)
    has_schedule_conflict: Mapped[bool] = mapped_column(sa.Boolean(), server_default="false", default=False)
    conflict_summary: Mapped[str | None] = mapped_column(sa.String())
    __table_args__ = (
        CheckConstraint("match_score BETWEEN 0 AND 100", name="match_score_range"),
        Index("uq_active_application", "job_id", "worker_id", unique=True,
              postgresql_where=text("status IN ('APPLIED', 'SHORTLISTED', 'ACCEPTED')"),
              sqlite_where=text("status IN ('APPLIED', 'SHORTLISTED', 'ACCEPTED')")),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id"), index=True)
    worker_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    match_score: Mapped[Decimal] = mapped_column(Money, default=0)
    match_reasons: Mapped[list] = mapped_column(Json, default=list, server_default='[]')
    cover_note: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[ApplicationStatus] = mapped_column(enum_type(ApplicationStatus), default=ApplicationStatus.APPLIED)
    applied_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
