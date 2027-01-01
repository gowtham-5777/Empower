from typing import Annotated
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class Feedback(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True, extra="forbid", from_attributes=True
    )
    behavioral_ratings: (
        dict[str, Annotated[int, Field(strict=True, ge=1, le=5)]] | None
    ) = None
    rating: int = Field(strict=True, ge=1, le=5)
    comment: str = Field(min_length=1, max_length=2000)


class PublicReview(Feedback):
    id: int
    created_at: datetime


class Ratings(BaseModel):
    avg_rating: Decimal
    total_reviews: int
    reviews: list[PublicReview]
