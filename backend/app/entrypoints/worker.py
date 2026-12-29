"""PostgreSQL is the durable queue. Only bounded, repeatable jobs are registered."""

import asyncio
import logging
import signal

from redis.exceptions import RedisError
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import settings
from app.core.runtime import resources
from app.domain.exceptions import Fault
from app.services.identity.erasure import erase_next
from app.services.jobs import claim, maintain, process
from app.services.mail.delivery import send_next, sweep_mail
from app.services.storage.objects import reconcile


async def serve():
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, lambda *_: loop.call_soon_threadsafe(stop.set))
    async with resources(settings) as rt:
        sweep = 0
        scan = 0
        failures = 0

        async def pulse():
            while not stop.is_set():
                try:
                    await rt.redis.set("ia:v1:worker", "up", ex=150)
                except RedisError, OSError:
                    logging.getLogger(__name__).warning('{"worker":"redis_unavailable"}')
                try:
                    await asyncio.wait_for(stop.wait(), timeout=25)
                except TimeoutError:
                    continue

        async with asyncio.TaskGroup() as group:
            group.create_task(pulse())
            while not stop.is_set():
                try:
                    if loop.time() >= sweep:
                        await maintain(rt)
                        await sweep_mail(rt)
                        sweep = loop.time() + 60
                    if loop.time() >= scan:
                        scan = loop.time() + 3600
                        await reconcile(rt)
                    await send_next(rt)
                    await erase_next(rt)
                    task = await claim(rt)
                    if task:
                        await process(rt, task)
                        failures = 0
                        continue
                    failures = 0
                except SQLAlchemyError, OSError, RedisError, TimeoutError, Fault:
                    failures = min(5, failures + 1)
                    logging.getLogger(__name__).warning('{"worker":"task_or_storage_unavailable"}')
                try:
                    await asyncio.wait_for(stop.wait(), timeout=max(2, 2**failures))
                except TimeoutError:
                    continue


if __name__ == "__main__":
    asyncio.run(serve(), loop_factory=asyncio.SelectorEventLoop)
