from app.models.types import Json
from sqlalchemy import CheckConstraint, ForeignKey, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, Created


class Review(Created, Base):
    __tablename__ = "reviews"
    behavioral_ratings_json: Mapped[dict | None] = mapped_column(Json)
    __table_args__ = (
        UniqueConstraint("engagement_id", "reviewer_id"),
        CheckConstraint("rating BETWEEN 1 AND 5", name="rating_range"),
        CheckConstraint("reviewer_id != reviewee_id", name="no_self_review"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    engagement_id: Mapped[int] = mapped_column(ForeignKey("engagements.id"), index=True)
    reviewer_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    reviewee_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    rating: Mapped[int]
    comment: Mapped[str] = mapped_column(Text, default="")

    @property
    def behavioral_ratings(self):
        return self.behavioral_ratings_json
