from datetime import datetime

from pydantic import BaseModel, ConfigDict


class Alert(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    body: str
    link_path: str | None
    is_read: bool
    created_at: datetime


class Inbox(BaseModel):
    unread_count: int
    notifications: list[Alert]
