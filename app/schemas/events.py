import json
import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, EmailStr, Field, field_validator


class VerifyCodeMailEvent(BaseModel):
    type: Literal["verify_code"]
    email: EmailStr
    code: str = Field(..., pattern=r"^\d{6}$")


class NotificationRequestedEvent(BaseModel):
    event_id: uuid.UUID
    user_id: uuid.UUID
    type: str = Field(..., min_length=1, max_length=64)
    title: str = Field(..., min_length=1, max_length=255)
    body: str = Field(default="", max_length=4000)
    data: dict[str, Any] | None = None

    @field_validator("data", mode="before")
    @classmethod
    def parse_data(cls, value: Any) -> Any:
        if value in (None, ""):
            return None
        if isinstance(value, str):
            return json.loads(value)
        return value


class UserRegisteredEvent(BaseModel):
    event_id: uuid.UUID
    user_id: uuid.UUID
    username: str = Field(..., min_length=1)
    occurred_at: datetime


class UserBlockedEvent(BaseModel):
    event_id: uuid.UUID
    user_id: uuid.UUID
    email: EmailStr
    occurred_at: datetime


class UserUnblockedEvent(BaseModel):
    event_id: uuid.UUID
    user_id: uuid.UUID
    occurred_at: datetime
