from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class OpenChat(BaseModel):
    job_id: int
    worker_id: int
    employer_id: int | None = None


class Text(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, from_attributes=True)
    body: str = Field(min_length=1, max_length=4000)


class ChatMessage(Text):
    safety_warning: str | None = None
    id: int
    sender_id: int
    created_at: datetime


class Thread(BaseModel):
    id: int
    job_id: int
    job_title: str
    counterpart_name: str
    last_message: str
    timestamp: datetime
