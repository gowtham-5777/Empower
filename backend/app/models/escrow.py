from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, Created, Timestamps
from app.models.enums import AccountBucket, EntryType, EscrowMode, EscrowStatus
from app.models.types import Money, enum_type


class EscrowRecord(Timestamps, Base):
    __tablename__ = "escrow_records"
    __table_args__ = (
        CheckConstraint("gross_amount > 0 AND platform_fee_amount >= 0 AND net_worker_amount >= 0", name="positive_amounts"),
        CheckConstraint("gross_amount = platform_fee_amount + net_worker_amount", name="amount_balance"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    engagement_id: Mapped[int] = mapped_column(ForeignKey("engagements.id"), unique=True)
    mode: Mapped[EscrowMode] = mapped_column(enum_type(EscrowMode))
    razorpay_order_id: Mapped[str | None] = mapped_column(String(100), unique=True)
    razorpay_payment_id: Mapped[str | None] = mapped_column(String(100), unique=True)
    gross_amount: Mapped[Decimal] = mapped_column(Money)
    platform_fee_amount: Mapped[Decimal] = mapped_column(Money)
    net_worker_amount: Mapped[Decimal] = mapped_column(Money)
    status: Mapped[EscrowStatus] = mapped_column(enum_type(EscrowStatus), default=EscrowStatus.INITIATED, index=True)


class LedgerEntry(Created, Base):
    __tablename__ = "ledger_entries"
    __table_args__ = (CheckConstraint("amount > 0", name="positive_amount"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    escrow_id: Mapped[int] = mapped_column(ForeignKey("escrow_records.id"), index=True)
    idempotency_key: Mapped[str] = mapped_column(String(160), unique=True)
    entry_type: Mapped[EntryType] = mapped_column(enum_type(EntryType))
    account_bucket: Mapped[AccountBucket] = mapped_column(enum_type(AccountBucket))
    amount: Mapped[Decimal] = mapped_column(Money)
    note: Mapped[str] = mapped_column(Text, default="")
