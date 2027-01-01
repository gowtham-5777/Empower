from datetime import date
from decimal import Decimal

from sqlalchemy import false, CheckConstraint, ForeignKey, ForeignKeyConstraint, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, Timestamps
from app.models.enums import EmploymentType, JobStatus, WageUnit
from app.models.types import Json, Money, enum_type


class Job(Timestamps, Base):
    __tablename__ = "jobs"
    __table_args__ = (
        ForeignKeyConstraint(["locality_id", "city_id"], ["localities.id", "localities.city_id"]),
        CheckConstraint("compensation_min >= 0 AND compensation_max >= compensation_min", name="valid_compensation"),
        CheckConstraint("vacancies >= 1 AND vacancies_filled >= 0 AND vacancies_filled <= vacancies", name="valid_capacity"),
        Index("ix_jobs_discovery", "city_id", "category_id", "status"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    employer_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("job_categories.id"), index=True)
    city_id: Mapped[int] = mapped_column(ForeignKey("cities.id"))
    locality_id: Mapped[int] = mapped_column(index=True)
    title: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(Text)
    employment_type: Mapped[EmploymentType] = mapped_column(enum_type(EmploymentType))
    compensation_min: Mapped[Decimal] = mapped_column(Money)
    compensation_max: Mapped[Decimal] = mapped_column(Money)
    pay_frequency: Mapped[WageUnit] = mapped_column(enum_type(WageUnit))
    duration_text: Mapped[str] = mapped_column(String(120))
    start_date: Mapped[date]
    working_hours: Mapped[str] = mapped_column(String(120))
    required_skills: Mapped[list] = mapped_column(Json, default=list)
    vacancies: Mapped[int] = mapped_column(default=1)
    vacancies_filled: Mapped[int] = mapped_column(default=0)
    is_sample_listing: Mapped[bool] = mapped_column(default=False, server_default=false(), index=True)
    is_bulk_campaign: Mapped[bool] = mapped_column(default=False)
    status: Mapped[JobStatus] = mapped_column(enum_type(JobStatus), default=JobStatus.DRAFT)
