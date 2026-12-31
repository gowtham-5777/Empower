from datetime import datetime
from decimal import Decimal
from typing import Literal

from app.models.enums import AccountBucket, EntryType
from app.schemas.engagement import NOTICE, EscrowSummary
from pydantic import BaseModel, ConfigDict, Field


class Payment(BaseModel):
    razorpay_order_id: str = Field(min_length=1, max_length=100)
    razorpay_payment_id: str = Field(min_length=1, max_length=100)
    razorpay_signature: str = Field(default="", max_length=256)


class Order(BaseModel):
    escrow_id: int
    mode: Literal["RAZORPAY_TEST", "SANDBOX_SIMULATOR"]
    key_id: str | None
    order_id: str
    amount_paise: int
    gross_amount: Decimal
    fee_amount: Decimal
    net_worker_amount: Decimal
    legal_notice: str = NOTICE


class Entry(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    entry_type: EntryType
    account_bucket: AccountBucket
    amount: Decimal
    note: str
    created_at: datetime


class Audit(EscrowSummary):
    platform_fee_pct: Decimal
    ledger_entries: list[Entry]
