from datetime import datetime
from decimal import Decimal
from typing import Literal

from app.models.enums import EngagementStatus, EscrowMode, EscrowStatus
from pydantic import BaseModel, ConfigDict, Field, HttpUrl

Role = Literal["worker", "employer"]
NOTICE = "Razorpay Test Mode preview only. Real-money payments and bank settlements are not live yet."


class DisputeInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    reason_category: str = Field(min_length=1, max_length=80)
    description: str = Field(min_length=1, max_length=5000)
    evidence_urls: list[HttpUrl] = Field(default_factory=list, max_length=10)


class EscrowSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    mode: EscrowMode
    status: EscrowStatus
    gross_amount: Decimal
    platform_fee_amount: Decimal
    net_worker_amount: Decimal
    legal_notice: str = NOTICE


class Counterpart(BaseModel):
    user_id: int
    name: str
    avg_rating: Decimal


class Agreement(BaseModel):
    dispute_id: int | None = None
    id: int
    job_id: int
    worker_id: int
    employer_id: int
    job: dict
    counterpart: Counterpart
    contract_terms_json: dict
    agreed_amount: Decimal
    platform_fee_pct: Decimal
    platform_fee_amount: Decimal
    net_worker_amount: Decimal
    employer_signed_at: datetime | None
    worker_signed_at: datetime | None
    status: EngagementStatus
    escrow: EscrowSummary | None
    can_review: bool
    has_reviewed: bool
    reviews: list[dict]
