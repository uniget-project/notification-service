import uuid
from dataclasses import dataclass
from typing import Any

from app.abstractions.errors import NotificationNotFoundError
from app.abstractions.notifications import INotificationRepository
from app.models.notifications import Notification
from app.services._cursor import decode_cursor, encode_cursor


@dataclass(slots=True)
class NotificationPage:
    items: list[Notification]
    next_cursor: str | None


class NotificationService:
    def __init__(self, notifications: INotificationRepository) -> None:
        self._notifications = notifications

    async def create(
        self,
        *,
        event_id: str,
        user_id: uuid.UUID,
        type: str,
        title: str,
        body: str,
        data: dict[str, Any] | None,
    ) -> bool:
        return await self._notifications.add_if_absent(
            event_id=event_id,
            user_id=user_id,
            type=type,
            title=title,
            body=body,
            data=data,
        )

    async def list_for_user(
        self,
        user_id: uuid.UUID,
        *,
        limit: int,
        cursor: str | None = None,
    ) -> NotificationPage:
        before = decode_cursor(cursor) if cursor else None
        items = await self._notifications.list_for_user(
            user_id, limit=limit + 1, before=before
        )
        next_cursor = None
        if len(items) > limit:
            items = items[:limit]
            last = items[-1]
            next_cursor = encode_cursor(last.created_at, last.id)
        return NotificationPage(items=items, next_cursor=next_cursor)

    async def unread_count(self, user_id: uuid.UUID) -> int:
        return await self._notifications.count_unread(user_id)

    async def mark_read(self, user_id: uuid.UUID, notification_id: uuid.UUID) -> None:
        if not await self._notifications.mark_read(user_id, notification_id):
            raise NotificationNotFoundError("Notification not found")

    async def mark_all_read(self, user_id: uuid.UUID) -> int:
        return await self._notifications.mark_all_read(user_id)
