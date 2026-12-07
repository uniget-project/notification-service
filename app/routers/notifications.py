import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from app.abstractions.errors import InvalidCursorError, NotificationNotFoundError
from app.core.security.deps import get_current_user
from app.schemas.notification import (
    MarkedReadSchema,
    NotificationOut,
    NotificationPageSchema,
    UnreadCountSchema,
)
from app.schemas.user import UserPayload
from app.services.notification_service import NotificationService
from app.use_cases.notifications import get_notification_service

router = APIRouter()


@router.get("", response_model=NotificationPageSchema)
async def list_notifications(
    limit: int = Query(20, ge=1, le=100),
    cursor: str | None = Query(None, max_length=256),
    current_user: UserPayload = Depends(get_current_user),
    service: NotificationService = Depends(get_notification_service),
) -> NotificationPageSchema:
    try:
        page = await service.list_for_user(
            current_user.user_id, limit=limit, cursor=cursor
        )
    except InvalidCursorError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc))
    return NotificationPageSchema(
        items=[NotificationOut.model_validate(item) for item in page.items],
        next_cursor=page.next_cursor,
    )


@router.get("/unread-count", response_model=UnreadCountSchema)
async def unread_count(
    current_user: UserPayload = Depends(get_current_user),
    service: NotificationService = Depends(get_notification_service),
) -> UnreadCountSchema:
    return UnreadCountSchema(unread=await service.unread_count(current_user.user_id))


@router.post("/read-all", response_model=MarkedReadSchema)
async def mark_all_read(
    current_user: UserPayload = Depends(get_current_user),
    service: NotificationService = Depends(get_notification_service),
) -> MarkedReadSchema:
    return MarkedReadSchema(marked=await service.mark_all_read(current_user.user_id))


@router.post("/{notification_id}/read", status_code=status.HTTP_204_NO_CONTENT)
async def mark_read(
    notification_id: uuid.UUID,
    current_user: UserPayload = Depends(get_current_user),
    service: NotificationService = Depends(get_notification_service),
) -> Response:
    try:
        await service.mark_read(current_user.user_id, notification_id)
    except NotificationNotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
