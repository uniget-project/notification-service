import uuid

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import settings
from app.core.security.tokens import JWTTokenProvider
from app.db.redis import RedisDep
from app.schemas.user import UserPayload

bearer_scheme = HTTPBearer(auto_error=False)

_token_provider = JWTTokenProvider()


def get_token_provider() -> JWTTokenProvider:
    return _token_provider


async def get_current_user(
    redis: RedisDep,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    tokens: JWTTokenProvider = Depends(get_token_provider),
) -> UserPayload:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None:
        raise credentials_exception

    payload = tokens.decode(credentials.credentials, expected_type="access")
    if not payload:
        raise credentials_exception

    user_id = payload.get("user_id")
    username = payload.get("username")
    if user_id is None or username is None:
        raise credentials_exception

    try:
        user = UserPayload(
            user_id=uuid.UUID(str(user_id)),
            username=username,
        )
    except (ValueError, TypeError):
        raise credentials_exception

    if await redis.sismember(settings.BLOCKED_USERS_KEY, str(user.user_id)):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "User is blocked")
    return user
