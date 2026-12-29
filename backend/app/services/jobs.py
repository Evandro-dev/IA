import asyncio
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from openai import APIStatusError, OpenAIError

import app.db.repositories.jobs as store
from app.ai.files import delete_remote
from app.core.runtime import Runtime
from app.db.models import Task
from app.db.repositories.audit import notice
from app.domain.exceptions import Fault
from app.policies import (
    decide_code_interpreter_policy,
    decide_web_search_policy,
    run_policy_evaluation,
)
from app.services.storage.objects import LOCAL, unlink_last
from app.services.storage.transfers import capture
from app.services.workspace.records import enqueue_cleanup, purge


async def maintain(rt: Runtime):
    now = datetime.now(UTC)
    async with rt.db.begin() as db:
        await store.expire_sessions(db, now)
        await store.interrupt_stale(db, now)
        for chat in await store.removed_conversations(db):
            await purge(db, chat)
        expired = await store.expired_files(db, now)
        for file in expired:
            enqueue_cleanup(db, file)


async def claim(rt: Runtime) -> Task | None:
    async with rt.db.begin() as db:
        row = await store.next_job(db)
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
                    file = await store.cleanup_file(db, job)
                if file and not file.remote.startswith(LOCAL):
                    await delete_remote(rt.ai, file)
                result = {"deleted": True}
            elif job.kind == "capture":
                async with rt.db() as db:
                    artifact = await store.artifact(db, job)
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
        current = await store.lock_lease(db, job)
        if not current:
            return
        current.failure = failure if result is None else None
        if result is not None:
            if file:
                await unlink_last(db, rt.cfg, file)
                await store.remove(db, file.id)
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
