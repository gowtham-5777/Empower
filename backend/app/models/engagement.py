import sqlalchemy as sa
from datetime import datetime,date
from decimal import Decimal

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Numeric
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, Timestamps
from app.models.enums import EngagementStatus
from app.models.types import Json, Money, enum_type


class Engagement(Timestamps, Base):
    __tablename__ = "engagements"
    signature_expires_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True))
    scheduled_start_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True))
    start_otp_verified_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True))
    completion_requested_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True))
    auto_release_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True))
    no_show_reported_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True))
    start_otp_code: Mapped[str | None] = mapped_column(sa.String(6))
    planned_days: Mapped[int] = mapped_column(sa.Integer(), server_default="1", default=1)
    verified_days: Mapped[int] = mapped_column(sa.Integer(), server_default="0", default=0)
    cancellation_policy_applied: Mapped[str | None] = mapped_column(sa.String())
    safety_flagged: Mapped[bool] = mapped_column(sa.Boolean(), server_default="false", default=False)
    __table_args__ = (
        CheckConstraint("employer_id != worker_id", name="distinct_participants"),
        CheckConstraint("agreed_amount > 0 AND platform_fee_amount >= 0 AND net_worker_amount >= 0", name="positive_amounts"),
        CheckConstraint("platform_fee_pct BETWEEN 3 AND 6", name="tiered_fee"),
        CheckConstraint("agreed_amount = platform_fee_amount + net_worker_amount", name="amount_balance"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id"), index=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("applications.id"), unique=True)
    employer_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    worker_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    agreed_amount: Mapped[Decimal] = mapped_column(Money)
    platform_fee_pct: Mapped[Decimal] = mapped_column(Numeric(5, 2))
    platform_fee_amount: Mapped[Decimal] = mapped_column(Money)
    net_worker_amount: Mapped[Decimal] = mapped_column(Money)
    contract_terms_json: Mapped[dict] = mapped_column(Json)
    employer_signed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    worker_signed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[EngagementStatus] = mapped_column(enum_type(EngagementStatus), default=EngagementStatus.PENDING_SIGNATURE)



class AttendanceLog(Base):
    __tablename__ = "attendance_logs"
    __table_args__ = (sa.UniqueConstraint("engagement_id","work_date"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    engagement_id: Mapped[int] = mapped_column(ForeignKey("engagements.id"))
    work_date: Mapped[date]
    checked_in_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    checked_in_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    verified_by_employer_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(default="LOGGED")
    notes: Mapped[str | None]
