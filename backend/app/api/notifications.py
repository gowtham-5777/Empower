from app.api.engagements import DB, Actor
from app.models import Notification as N
from app.schemas.notification import Alert, Inbox
from fastapi import APIRouter, HTTPException
from sqlalchemy import func, select, update

router = APIRouter(prefix="/api/notifications", tags=["Notifications"])


@router.get("", response_model=Inbox)
def recent(db: DB, user: Actor):
    count = db.scalar(
        select(func.count(N.id)).filter_by(user_id=user.id, is_read=False)
    )
    return dict(
        unread_count=count,
        notifications=list(
            db.scalars(
                select(N).filter_by(user_id=user.id).order_by(N.id.desc()).limit(30)
            )
        ),
    )


@router.patch("/{id}/read", response_model=Alert)
def mark(id: int, db: DB, user: Actor):
    item = db.scalar(select(N).filter_by(id=id, user_id=user.id))
    if not item:
        raise HTTPException(404, "Notification not found")
    item.is_read = True
    db.commit()
    return item


@router.post("/read-all")
def mark_all(db: DB, user: Actor):
    db.execute(update(N).filter_by(user_id=user.id, is_read=False).values(is_read=True))
    db.commit()
    return {"unread_count": 0}
