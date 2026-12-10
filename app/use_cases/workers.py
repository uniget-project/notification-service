from contextlib import asynccontextmanager
from typing import AsyncIterator

from redis.asyncio import Redis

from app.core.config import settings
from app.core.mail.smtp import SmtpMailSender
from app.db.session import async_session_maker
from app.repositories.notification_repository import NotificationRepository
from app.repositories.sent_mail import SentMailRepository
from app.services.email_service import EmailService
from app.services.notification_service import NotificationService
from app.workers.consumer import StreamConsumer
from app.workers.handlers import (
    MailOutboxHandler,
    NotificationRequestedHandler,
    UserBlockedHandler,
    UserRegisteredHandler,
    UserUnblockedHandler,
)


@asynccontextmanager
async def notification_service_scope() -> AsyncIterator[NotificationService]:
    async with async_session_maker() as session:
        try:
            yield NotificationService(notifications=NotificationRepository(session))
        except Exception:
            await session.rollback()
            raise


def build_email_service(redis: Redis) -> EmailService:
    return EmailService(sender=SmtpMailSender(), sent=SentMailRepository(redis))


def build_consumers(redis: Redis) -> list[StreamConsumer]:
    return [
        StreamConsumer(
            redis,
            stream=settings.MAIL_STREAM,
            dead_stream=settings.MAIL_DEAD_STREAM,
            handler=MailOutboxHandler(email=build_email_service(redis)),
            delete_after_ack=True,
            redact_fields=("code", "email"),
            max_deliveries=settings.MAIL_MAX_DELIVERIES,
        ),
        StreamConsumer(
            redis,
            stream=settings.NOTIFICATION_STREAM,
            dead_stream=settings.NOTIFICATION_DEAD_STREAM,
            handler=NotificationRequestedHandler(scope=notification_service_scope),
        ),
        StreamConsumer(
            redis,
            stream=settings.USER_REGISTERED_STREAM,
            dead_stream=settings.USER_REGISTERED_DEAD_STREAM,
            handler=UserRegisteredHandler(scope=notification_service_scope),
        ),
        StreamConsumer(
            redis,
            stream=settings.USER_BLOCKED_STREAM,
            dead_stream=settings.USER_BLOCKED_DEAD_STREAM,
            handler=UserBlockedHandler(email=build_email_service(redis)),
            redact_fields=("email",),
            max_deliveries=settings.MAIL_MAX_DELIVERIES,
        ),
        StreamConsumer(
            redis,
            stream=settings.USER_UNBLOCKED_STREAM,
            dead_stream=settings.USER_UNBLOCKED_DEAD_STREAM,
            handler=UserUnblockedHandler(scope=notification_service_scope),
        ),
    ]
