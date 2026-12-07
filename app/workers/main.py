import asyncio
import logging
import signal

from redis.asyncio import Redis

from app.core.config import settings
from app.db.redis import close_redis, get_redis_pool
from app.db.session import engine
from app.use_cases.workers import build_consumers

logging.basicConfig(
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger(f"{settings.SERVICE_NAME}.worker")


async def run() -> None:
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            loop.add_signal_handler(sig, stop.set)
        except NotImplementedError:
            pass

    redis = Redis(connection_pool=get_redis_pool())
    try:
        consumers = build_consumers(redis)
        async with asyncio.TaskGroup() as group:
            for consumer in consumers:
                group.create_task(consumer.run(stop))
    finally:
        await redis.aclose()
        await close_redis()
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(run())
