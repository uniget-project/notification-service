from fastapi import Depends

from app.db.session import SessionDep
from app.repositories.notification_repository import NotificationRepository
from app.services.notification_service import NotificationService


def get_notification_repository(session: SessionDep) -> NotificationRepository:
    return NotificationRepository(session)


def get_notification_service(
    notifications: NotificationRepository = Depends(get_notification_repository),
) -> NotificationService:
    return NotificationService(notifications=notifications)
