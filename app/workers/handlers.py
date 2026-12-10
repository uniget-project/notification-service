import logging
import time
from contextlib import AbstractAsyncContextManager
from typing import Callable

from pydantic import ValidationError

from app.abstractions.errors import InvalidRecipientError, PermanentEventError
from app.core.config import settings
from app.schemas.events import (
    NotificationRequestedEvent,
    UserBlockedEvent,
    UserRegisteredEvent,
    UserUnblockedEvent,
    VerifyCodeMailEvent,
)
from app.services.email_service import EmailService
from app.services.notification_service import NotificationService

logger = logging.getLogger(__name__)

NotificationServiceScope = Callable[[], AbstractAsyncContextManager[NotificationService]]


def _message_age_sec(message_id: str) -> float:
    created_ms = int(message_id.split("-", 1)[0])
    return time.time() - created_ms / 1000


class MailOutboxHandler:
    def __init__(
        self,
        email: EmailService,
        max_age_sec: int = settings.MAIL_MAX_AGE_SEC,
    ) -> None:
        self._email = email
        self._max_age_sec = max_age_sec

    async def handle(self, message_id: str, fields: dict[str, str]) -> None:
        if fields.get("type") != "verify_code":
            raise PermanentEventError(f"Unknown mail type: {fields.get('type')!r}")

        try:
            event = VerifyCodeMailEvent.model_validate(fields)
        except ValidationError as exc:
            raise PermanentEventError("Invalid verify_code event") from exc

        if _message_age_sec(message_id) > self._max_age_sec:
            logger.info("skip expired verify_code id=%s", message_id)
            return

        try:
            await self._email.send_verification_code(
                message_id=message_id,
                email=str(event.email),
                code=event.code,
            )
        except InvalidRecipientError as exc:
            raise PermanentEventError(str(exc)) from exc


class NotificationRequestedHandler:
    def __init__(self, scope: NotificationServiceScope) -> None:
        self._scope = scope

    async def handle(self, message_id: str, fields: dict[str, str]) -> None:
        try:
            event = NotificationRequestedEvent.model_validate(fields)
        except ValidationError as exc:
            raise PermanentEventError("Invalid notification.requested event") from exc

        async with self._scope() as service:
            await service.create(
                event_id=str(event.event_id),
                user_id=event.user_id,
                type=event.type,
                title=event.title,
                body=event.body,
                data=event.data,
            )


class UserRegisteredHandler:
    def __init__(self, scope: NotificationServiceScope) -> None:
        self._scope = scope

    async def handle(self, message_id: str, fields: dict[str, str]) -> None:
        try:
            event = UserRegisteredEvent.model_validate(fields)
        except ValidationError as exc:
            raise PermanentEventError("Invalid user.registered event") from exc

        async with self._scope() as service:
            await service.create(
                event_id=str(event.event_id),
                user_id=event.user_id,
                type="welcome",
                title="Добро пожаловать в Uniget",
                body=(
                    f"{event.username}, рады видеть вас! "
                    "Заполните профиль, чтобы подобрать вузы."
                ),
                data=None,
            )


class UserBlockedHandler:
    def __init__(self, email: EmailService) -> None:
        self._email = email

    async def handle(self, message_id: str, fields: dict[str, str]) -> None:
        try:
            event = UserBlockedEvent.model_validate(fields)
        except ValidationError as exc:
            raise PermanentEventError("Invalid user.blocked event") from exc

        try:
            await self._email.send_blocked_notice(
                event_id=str(event.event_id),
                email=str(event.email),
            )
        except InvalidRecipientError as exc:
            raise PermanentEventError(str(exc)) from exc


class UserUnblockedHandler:
    def __init__(self, scope: NotificationServiceScope) -> None:
        self._scope = scope

    async def handle(self, message_id: str, fields: dict[str, str]) -> None:
        try:
            event = UserUnblockedEvent.model_validate(fields)
        except ValidationError as exc:
            raise PermanentEventError("Invalid user.unblocked event") from exc

        async with self._scope() as service:
            await service.create(
                event_id=str(event.event_id),
                user_id=event.user_id,
                type="unblocked",
                title="Аккаунт разблокирован",
                body="Доступ к Uniget восстановлен.",
                data=None,
            )
