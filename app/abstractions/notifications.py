import uuid
from datetime import datetime
from typing import Any, Protocol, runtime_checkable

from app.models.notifications import Notification


@runtime_checkable
class INotificationRepository(Protocol):
    async def add_if_absent(
        self,
        *,
        event_id: str,
        user_id: uuid.UUID,
        type: str,
        title: str,
        body: str,
        data: dict[str, Any] | None,
    ) -> bool: ...

    async def list_for_user(
        self,
        user_id: uuid.UUID,
        *,
        limit: int,
        before: tuple[datetime, uuid.UUID] | None = None,
    ) -> list[Notification]: ...

    async def count_unread(self, user_id: uuid.UUID) -> int: ...
    async def mark_read(self, user_id: uuid.UUID, notification_id: uuid.UUID) -> bool: ...
    async def mark_all_read(self, user_id: uuid.UUID) -> int: ...
