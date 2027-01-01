import sqlalchemy as sa
from decimal import Decimal

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, ForeignKeyConstraint, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, Timestamps
from app.models.enums import Availability, EmployerType, VerificationStatus, WageUnit
from app.models.types import Json, Money, enum_type


class WorkerProfile(Timestamps, Base):
    __tablename__ = "worker_profiles"
    trust_tier: Mapped[str] = mapped_column(sa.String(), server_default="UNVERIFIED", default='UNVERIFIED')
    completed_engagements_count: Mapped[int] = mapped_column(sa.Integer(), server_default="0", default=0)
    no_show_count: Mapped[int] = mapped_column(sa.Integer(), server_default="0", default=0)
    completion_rate_pct: Mapped[float] = mapped_column(sa.Float(), server_default="100.0", default=100.0)
    on_time_rate_pct: Mapped[float] = mapped_column(sa.Float(), server_default="100.0", default=100.0)
    behavioral_summary_json: Mapped[dict | None] = mapped_column(Json)
    __table_args__ = (
        ForeignKeyConstraint(["locality_id", "city_id"], ["localities.id", "localities.city_id"]),
        CheckConstraint("experience_years >= 0 AND expected_wage >= 0", name="nonnegative_work_values"),
        CheckConstraint("avg_rating BETWEEN 0 AND 5 AND total_reviews >= 0", name="valid_rating"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True)
    full_name: Mapped[str] = mapped_column(String(120))
    city_id: Mapped[int] = mapped_column(ForeignKey("cities.id"), index=True)
    locality_id: Mapped[int] = mapped_column(index=True)
    primary_category_ids: Mapped[list] = mapped_column(Json)
    skills: Mapped[list] = mapped_column(Json, default=list)
    experience_years: Mapped[int] = mapped_column(default=0)
    expected_wage: Mapped[Decimal] = mapped_column(Money, default=0)
    wage_unit: Mapped[WageUnit] = mapped_column(enum_type(WageUnit), default=WageUnit.DAILY)
    availability_status: Mapped[Availability] = mapped_column(enum_type(Availability), default=Availability.AVAILABLE)
    bio: Mapped[str] = mapped_column(Text, default="")
    languages: Mapped[list] = mapped_column(Json, default=list)
    verification_status: Mapped[VerificationStatus] = mapped_column(enum_type(VerificationStatus), default=VerificationStatus.UNVERIFIED)
    avg_rating: Mapped[Decimal] = mapped_column(Money, default=0)
    total_reviews: Mapped[int] = mapped_column(default=0)
    onboarding_completed: Mapped[bool] = mapped_column(Boolean, default=False)
    user: Mapped["User"] = relationship(back_populates="worker_profile")


class EmployerProfile(Timestamps, Base):
    __tablename__ = "employer_profiles"
    behavioral_summary_json: Mapped[dict | None] = mapped_column(Json)
    __table_args__ = (
        ForeignKeyConstraint(["locality_id", "city_id"], ["localities.id", "localities.city_id"]),
        CheckConstraint("avg_rating BETWEEN 0 AND 5 AND total_reviews >= 0", name="valid_rating"),
        CheckConstraint("employer_type != 'ORGANIZATION' OR (business_name IS NOT NULL AND industry IS NOT NULL AND business_reg_number IS NOT NULL)", name="organization_fields"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True)
    employer_type: Mapped[EmployerType] = mapped_column(enum_type(EmployerType))
    display_name: Mapped[str] = mapped_column(String(120))
    business_name: Mapped[str | None] = mapped_column(String(160))
    industry: Mapped[str | None] = mapped_column(String(100))
    business_reg_number: Mapped[str | None] = mapped_column(String(80))
    city_id: Mapped[int] = mapped_column(ForeignKey("cities.id"), index=True)
    locality_id: Mapped[int] = mapped_column(index=True)
    bio: Mapped[str] = mapped_column(Text, default="")
    logo_url: Mapped[str | None] = mapped_column(String(500))
    verification_status: Mapped[VerificationStatus] = mapped_column(enum_type(VerificationStatus), default=VerificationStatus.UNVERIFIED)
    avg_rating: Mapped[Decimal] = mapped_column(Money, default=0)
    total_reviews: Mapped[int] = mapped_column(default=0)
    onboarding_completed: Mapped[bool] = mapped_column(Boolean, default=False)
    user: Mapped["User"] = relationship(back_populates="employer_profile")
