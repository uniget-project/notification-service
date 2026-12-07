import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class NotificationOut(BaseModel):
    id: uuid.UUID
    type: str
    title: str
    body: str
    data: dict[str, Any] | None
    read_at: datetime | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class NotificationPageSchema(BaseModel):
    items: list[NotificationOut]
    next_cursor: str | None


class UnreadCountSchema(BaseModel):
    unread: int


class MarkedReadSchema(BaseModel):
    marked: int
