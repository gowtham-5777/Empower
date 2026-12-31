from app.api.engagements import DB, Actor, Role
from app.models import Message
from app.schemas.chat import ChatMessage, OpenChat, Text, Thread
from app.services import chat_service as service
from fastapi import APIRouter, Query
from sqlalchemy import select

router = APIRouter(prefix="/api/conversations", tags=["Chat"])


@router.post("")
def open_thread(db: DB, user: Actor, data: OpenChat):
    return service.open_thread(db, user.id, data)


@router.get("", response_model=list[Thread])
def threads(db: DB, user: Actor, role: Role | None = None):
    return service.threads(db, user.id, role)


@router.get("/{conversation_id}/messages", response_model=list[ChatMessage])
def messages(
    conversation_id: int,
    db: DB,
    user: Actor,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    service.member(db, conversation_id, user.id)
    rows = db.scalars(
        select(Message)
        .filter_by(conversation_id=conversation_id)
        .order_by(Message.id.desc())
        .offset(offset)
        .limit(limit)
    )
    return list(rows)[::-1]


@router.post("/{conversation_id}/messages", response_model=ChatMessage)
def send(conversation_id: int, db: DB, user: Actor, data: Text):
    return service.send(
        db, service.member(db, conversation_id, user.id), user.id, data.body
    )
