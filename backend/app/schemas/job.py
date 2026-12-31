from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from app.models.enums import EmploymentType, WageUnit
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Amount = Annotated[Decimal, Field(gt=0, max_digits=12, decimal_places=2)]
Skill = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)
]


class JobInput(BaseModel):
    model_config = ConfigDict(
        extra="forbid", str_strip_whitespace=True, from_attributes=True
    )
    category_id: int = Field(gt=0)
    city_id: int = Field(gt=0)
    locality_id: int = Field(gt=0)
    title: str = Field(min_length=1, max_length=160)
    description: str = Field(min_length=1, max_length=10000)
    employment_type: EmploymentType
    compensation_min: Amount
    compensation_max: Amount
    pay_frequency: WageUnit
    duration_text: str = Field(min_length=1, max_length=120)
    start_date: date
    working_hours: str = Field(min_length=1, max_length=120)
    required_skills: list[Skill] = Field(default_factory=list, max_length=50)
    vacancies: int = Field(default=1, ge=1, le=2147483647)
    is_bulk_campaign: bool = False
    status: Literal["DRAFT", "OPEN"] = "DRAFT"

    @model_validator(mode="after")
    def check_pay(self):
        if self.compensation_min > self.compensation_max:
            raise ValueError("Maximum pay must cover minimum pay")
        return self


class Discovery(BaseModel):
    q: str = Field(default="", max_length=160)
    city_id: int | None = None
    locality_id: int | None = None
    category_id: int | None = None
    employment_type: EmploymentType | None = None
    pay_frequency: WageUnit | None = None
    min_pay: Decimal | None = Field(default=None, ge=0)
    max_pay: Decimal | None = Field(default=None, ge=0)
    is_bulk_campaign: bool | None = None
    sort_by: Literal["newest", "highest_pay", "best_match"] = "newest"
    page: int = Field(default=1, ge=1)
    limit: int = Field(default=12, ge=1, le=100)

    @model_validator(mode="after")
    def check_pay(self):
        if (
            self.min_pay is not None
            and self.max_pay is not None
            and self.min_pay > self.max_pay
        ):
            raise ValueError("Invalid pay range")
        return self
