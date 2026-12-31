from app.api.engagements import DB, Actor, Locked, Role
from app.models import Review
from app.schemas.review import Feedback, PublicReview, Ratings
from app.services import review_service as service
from fastapi import APIRouter

router = APIRouter(tags=["Reviews"])


@router.post("/api/engagements/{engagement_id}/reviews", response_model=PublicReview)
def submit(e: Locked, db: DB, user: Actor, data: Feedback):
    return service.submit(db, e, user.id, data)


@router.get("/api/users/{user_id}/reviews", response_model=Ratings)
def reviews(user_id: int, role: Role, db: DB):
    p = service.profile(db, user_id, role)
    return dict(
        avg_rating=p.avg_rating,
        total_reviews=p.total_reviews,
        reviews=list(
            db.scalars(service.received(user_id, role).order_by(Review.id.desc()))
        ),
    )
