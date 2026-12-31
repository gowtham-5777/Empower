from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.models.enums import Availability, DocType, EmployerType, WageUnit

ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]


class ProofInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    doc_type: DocType
    doc_number_masked: str = Field(pattern=r"^\*{4}[A-Za-z0-9]{4}$")


class ProfileBase(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    city_id: int = Field(gt=0)
    locality_id: int = Field(gt=0)
    bio: str = Field(default="", max_length=2000)
    proof: ProofInput | None = None


class WorkerInput(ProfileBase):
    full_name: ShortText
    primary_category_ids: list[int] = Field(min_length=1, max_length=21)
    skills: list[ShortText] = Field(min_length=1, max_length=30)
    experience_years: int = Field(default=0, ge=0, le=70)
    expected_wage: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    wage_unit: WageUnit = WageUnit.DAILY
    availability_status: Availability = Availability.AVAILABLE
    languages: list[ShortText] = Field(default_factory=list, max_length=20)


class EmployerInput(ProfileBase):
    employer_type: EmployerType
    display_name: ShortText
    business_name: ShortText | None = None
    industry: ShortText | None = None
    business_reg_number: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=80)] | None = None

    @model_validator(mode="after")
    def tier_fields(self):
        business = (self.business_name, self.industry, self.business_reg_number)
        if self.employer_type == EmployerType.ORGANIZATION and not all(business):
            raise ValueError("Organization name, industry and business registration number are required")
        if self.employer_type == EmployerType.INDIVIDUAL and any(business):
            raise ValueError("Business fields belong to organization onboarding")
        return self
