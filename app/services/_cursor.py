import base64
import binascii
import uuid
from datetime import datetime

from app.abstractions.errors import InvalidCursorError


def encode_cursor(created_at: datetime, notification_id: uuid.UUID) -> str:
    raw = f"{created_at.isoformat()}|{notification_id}"
    return base64.urlsafe_b64encode(raw.encode("utf-8")).decode("ascii")


def decode_cursor(cursor: str) -> tuple[datetime, uuid.UUID]:
    try:
        raw = base64.urlsafe_b64decode(cursor.encode("ascii")).decode("utf-8")
        created_at, notification_id = raw.split("|", 1)
        parsed = datetime.fromisoformat(created_at)
        if parsed.tzinfo is None:
            raise ValueError("naive datetime")
        return parsed, uuid.UUID(notification_id)
    except (binascii.Error, UnicodeError, ValueError) as exc:
        raise InvalidCursorError("Invalid cursor") from exc
