import asyncio
import logging

from redis.asyncio import Redis
from redis.exceptions import RedisError, ResponseError

from app.abstractions.errors import PermanentEventError
from app.abstractions.events import IEventHandler
from app.core.config import settings

logger = logging.getLogger(__name__)


class StreamConsumer:
    def __init__(
        self,
        redis: Redis,
        *,
        stream: str,
        dead_stream: str,
        handler: IEventHandler,
        delete_after_ack: bool = False,
        redact_fields: tuple[str, ...] = (),
        group: str = settings.CONSUMER_GROUP,
        consumer: str = settings.CONSUMER_NAME,
        block_ms: int = settings.STREAM_BLOCK_MS,
        batch_size: int = settings.STREAM_BATCH_SIZE,
        claim_idle_ms: int = settings.STREAM_CLAIM_IDLE_MS,
        max_deliveries: int = settings.STREAM_MAX_DELIVERIES,
    ) -> None:
        self._r = redis
        self._stream = stream
        self._dead_stream = dead_stream
        self._handler = handler
        self._delete_after_ack = delete_after_ack
        self._redact_fields = redact_fields
        self._group = group
        self._consumer = consumer
        self._block_ms = block_ms
        self._batch_size = batch_size
        self._claim_idle_ms = claim_idle_ms
        self._max_deliveries = max_deliveries
        self._claim_cursor = "0-0"

    async def ensure_group(self) -> None:
        try:
            await self._r.xgroup_create(self._stream, self._group, id="0", mkstream=True)
        except ResponseError as exc:
            if "BUSYGROUP" not in str(exc):
                raise

    async def run(self, stop: asyncio.Event) -> None:
        await self.ensure_group()
        logger.info("consumer started stream=%s group=%s", self._stream, self._group)
        while not stop.is_set():
            try:
                await self._reclaim_stale()
                await self._read_new()
            except ResponseError as exc:
                if "NOGROUP" in str(exc):
                    logger.warning("group missing, recreating stream=%s", self._stream)
                    await self.ensure_group()
                    continue
                logger.exception("redis error stream=%s", self._stream)
                await asyncio.sleep(1)
            except RedisError:
                logger.exception("redis error stream=%s", self._stream)
                await asyncio.sleep(1)
        logger.info("consumer stopped stream=%s", self._stream)

    async def _read_new(self) -> None:
        response = await self._r.xreadgroup(
            self._group,
            self._consumer,
            {self._stream: ">"},
            count=self._batch_size,
            block=self._block_ms,
        )
        for _, messages in response or []:
            for message_id, fields in messages:
                await self._process(message_id, fields)

    async def _reclaim_stale(self) -> None:
        result = await self._r.xautoclaim(
            self._stream,
            self._group,
            self._consumer,
            min_idle_time=self._claim_idle_ms,
            start_id=self._claim_cursor,
            count=self._batch_size,
        )
        self._claim_cursor = result[0]
        for message_id, fields in result[1]:
            if message_id is None or fields is None:
                continue
            if await self._delivery_count(message_id) > self._max_deliveries:
                await self._dead_letter(message_id, fields, "max deliveries exceeded")
                continue
            await self._process(message_id, fields)

    async def _delivery_count(self, message_id: str) -> int:
        pending = await self._r.xpending_range(
            self._stream,
            self._group,
            min=message_id,
            max=message_id,
            count=1,
        )
        if not pending:
            return 0
        return int(pending[0]["times_delivered"])

    async def _process(self, message_id: str, fields: dict[str, str]) -> None:
        try:
            await self._handler.handle(message_id, fields)
        except PermanentEventError as exc:
            await self._dead_letter(message_id, fields, str(exc))
            return
        except Exception:
            logger.exception("handler failed stream=%s id=%s", self._stream, message_id)
            return
        await self._ack(message_id)

    async def _ack(self, message_id: str) -> None:
        await self._r.xack(self._stream, self._group, message_id)
        if self._delete_after_ack:
            await self._r.xdel(self._stream, message_id)

    async def _dead_letter(self, message_id: str, fields: dict[str, str], reason: str) -> None:
        logger.warning(
            "dead letter stream=%s id=%s reason=%s", self._stream, message_id, reason
        )
        kept = {k: v for k, v in fields.items() if k not in self._redact_fields}
        await self._r.xadd(
            self._dead_stream,
            {
                **kept,
                "source_stream": self._stream,
                "source_id": message_id,
                "error": reason,
            },
            maxlen=100_000,
            approximate=True,
        )
        await self._ack(message_id)
