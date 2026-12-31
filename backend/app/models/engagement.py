from datetime import datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Numeric
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, Timestamps
from app.models.enums import EngagementStatus
from app.models.types import Json, Money, enum_type


class Engagement(Timestamps, Base):
    __tablename__ = "engagements"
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
