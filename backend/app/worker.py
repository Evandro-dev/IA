"""PostgreSQL is the durable queue. Only bounded, repeatable jobs are registered."""

import asyncio
import logging
import signal
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from openai import APIStatusError, OpenAIError
from redis.exceptions import RedisError
from sqlalchemy import delete, func, select, update
from sqlalchemy.exc import SQLAlchemyError

from app.ai.files import delete_remote
from app.core.config import settings
from app.core.runtime import Runtime, resources
from app.db.models import Conversation, Resource, Run, Session, Task
from app.db.repositories.audit import notice
from app.domain.exceptions import Fault
from app.policies import (
    decide_code_interpreter_policy,
    decide_web_search_policy,
    run_policy_evaluation,
)
from app.services.identity.erasure import erase_next
from app.services.mail.delivery import send_next, sweep_mail
from app.services.storage.objects import LOCAL, reconcile, unlink_last
from app.services.storage.transfers import capture
from app.services.workspace.records import enqueue_cleanup, purge


async def maintain(rt: Runtime):
    now = datetime.now(UTC)
    async with rt.db.begin() as db:
        await db.execute(delete(Session).where(Session.expires_at <= now))
        await db.execute(
            update(Run)
            .where(Run.status == "running", Run.created_at < now - timedelta(minutes=10))
            .values(status="interrupted", finished_at=now)
        )
        for chat in await db.scalars(
            select(Conversation)
            .where(Conversation.removed_at.is_not(None))
            .limit(50)
            .with_for_update(skip_locked=True)
        ):
            await purge(db, chat)
        expired = await db.scalars(
            select(Resource)
            .where(
                Resource.expires_at <= now,
                Resource.deleting.is_(False),
                Resource.saved.is_(False),
                Resource.project_id.is_(None),
                Resource.conversation_id.is_(None),
            )
            .limit(50)
            .with_for_update(skip_locked=True)
        )
        for file in expired:
            enqueue_cleanup(db, file)


async def claim(rt: Runtime) -> Task | None:
    async with rt.db.begin() as db:
        row = await db.scalar(
            select(Task)
            .where(Task.state.in_(["queued", "running"]), Task.available_at <= func.now())
            .order_by(Task.available_at, Task.id)
            .limit(1)
            .with_for_update(skip_locked=True)
        )
        if not row:
            return None
        if row.attempts >= 3:
            row.state = "failed"
            row.failure = "lease_expired"
            row.lease = None
            notice(db, row, "task.failed")
            return None
        row.state = "running"
        row.lease = uuid4()
        row.attempts += 1
        row.available_at = datetime.now(UTC) + timedelta(seconds=120)
        notice(db, row, "task.running")
        return row


def local(task: Task):
    if task.kind == "policy_eval":
        return run_policy_evaluation(include_cases=False)
    if task.kind == "tool_plan":
        text = str(task.payload["goal"])
        return {
            "web": decide_web_search_policy(user_text=text, context_text=""),
            "code": decide_code_interpreter_policy(
                user_text=text, context_text="", attachment_hints=[], previous_container_id=None
            ),
        }
    raise ValueError("Tarefa não registrada")


async def process(rt: Runtime, job: Task):
    result = None
    failure = None
    file = None
    try:
        async with asyncio.timeout(90):
            if job.kind == "cleanup":
                async with rt.db() as db:
                    file = await db.scalar(
                        select(Resource).where(
                            Resource.id == job.payload["resource"],
                            Resource.owner == job.owner,
                            Resource.deleting.is_(True),
                        )
                    )
                if file and not file.remote.startswith(LOCAL):
                    await delete_remote(rt.ai, file)
                result = {"deleted": True}
            elif job.kind == "capture":
                async with rt.db() as db:
                    artifact = await db.scalar(
                        select(Resource).where(
                            Resource.id == job.payload["resource"], Resource.owner == job.owner
                        )
                    )
                if artifact and not artifact.deleting:
                    await capture(rt, artifact)
                result = {"captured": bool(artifact and not artifact.deleting)}
            else:
                result = await asyncio.to_thread(local, job)
    except Fault as exc:
        failure = exc.code
    except APIStatusError as exc:
        failure = (
            "transient" if exc.status_code >= 500 or exc.status_code == 429 else "provider_refused"
        )
    except OpenAIError, TimeoutError, OSError:
        failure = "transient"
    except ValueError, KeyError, RuntimeError:
        # Keep job content and provider exceptions out of logs.
        result = None
    async with rt.db.begin() as db:
        current = await db.scalar(
            select(Task)
            .where(Task.id == job.id, Task.lease == job.lease, Task.state == "running")
            .with_for_update()
        )
        if not current:
            return
        current.failure = failure if result is None else None
        if result is not None:
            if file:
                await unlink_last(db, rt.cfg, file)
                await db.execute(delete(Resource).where(Resource.id == file.id))
            current.state = "done"
            current.result = result
        else:
            current.state = (
                "failed"
                if job.attempts >= 3
                or failure in {"ai_disabled", "provider_refused", "quota_storage", "missing"}
                else "queued"
            )
            current.available_at = datetime.now(UTC) + timedelta(seconds=2**job.attempts)
        current.lease = None
        notice(db, current, "task." + current.state)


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
