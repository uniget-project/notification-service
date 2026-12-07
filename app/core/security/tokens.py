import jwt
from jwt import InvalidTokenError

from app.core.config import settings


class JWTTokenProvider:
    def __init__(
        self,
        secret_key: str = settings.SECRET_KEY,
        algorithm: str = settings.ALGORITHM,
    ) -> None:
        if not secret_key:
            raise ValueError("SECRET_KEY must be set for JWT")
        self._secret = secret_key
        self._alg = algorithm

    def decode(self, token: str, expected_type: str | None = None) -> dict | None:
        try:
            payload = jwt.decode(
                token,
                self._secret,
                algorithms=[self._alg],
                options={"require": ["exp", "type"]},
            )
        except InvalidTokenError:
            return None
        if expected_type and payload.get("type") != expected_type:
            return None
        return payload
