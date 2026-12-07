from redis.asyncio import Redis

from app.core.config import settings


class SentMailRepository:
    def __init__(self, redis: Redis) -> None:
        self._r = redis

    @staticmethod
    def _sent_key(message_id: str) -> str:
        return f"notification:mail:sent:{message_id}"

    @staticmethod
    def _lock_key(message_id: str) -> str:
        return f"notification:mail:lock:{message_id}"

    async def is_sent(self, message_id: str) -> bool:
        return bool(await self._r.exists(self._sent_key(message_id)))

    async def try_lock(self, message_id: str) -> bool:
        acquired = await self._r.set(
            self._lock_key(message_id),
            "1",
            ex=settings.SMTP_TIMEOUT_SEC * 4,
            nx=True,
        )
        return bool(acquired)

    async def unlock(self, message_id: str) -> None:
        await self._r.delete(self._lock_key(message_id))

    async def mark_sent(self, message_id: str) -> None:
        await self._r.set(self._sent_key(message_id), "1", ex=settings.MAIL_SENT_TTL_SEC)
