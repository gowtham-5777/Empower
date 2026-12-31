from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, HttpUrl, model_validator, StrictBool


class Input(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


class ResponseInput(Input):
    statement: str = Field(default="", max_length=5000)
    evidence_urls: list[HttpUrl] = Field(default_factory=list, max_length=10)

    @model_validator(mode="after")
    def content(self):
        if not self.statement and not self.evidence_urls:
            raise ValueError("Add a statement or evidence")
        return self


class Review(Input):
    decision: Literal["APPROVE", "REJECT"]
    reviewer_notes: str = Field(default="", max_length=3000)

    @model_validator(mode="after")
    def notes(self):
        if self.decision == "REJECT" and not self.reviewer_notes:
            raise ValueError("Explain the rejection")
        return self


class Resolution(Input):
    resolution_type: Literal["FULL_RELEASE", "PARTIAL_SPLIT", "FULL_REFUND"]
    worker_payout_pct: int | None = Field(default=None, strict=True, ge=0, le=100)
    admin_notes: str = Field(min_length=10, max_length=5000)

    @model_validator(mode="after")
    def percentage(self):
        fixed = {"FULL_RELEASE": 100, "FULL_REFUND": 0}.get(self.resolution_type)
        if self.worker_payout_pct is None:
            self.worker_payout_pct = fixed
        if (fixed is None and self.worker_payout_pct in (None, 0, 100)) or (
            fixed is not None and self.worker_payout_pct != fixed
        ):
            raise ValueError("Percentage must match resolution")
        return self


class Moderation(Input):
    reason: str = Field(min_length=1, max_length=2000)


class UserStatus(Moderation):
    is_active: StrictBool


class JobAction(Moderation):
    action: Literal["CLOSE", "CANCEL"]
