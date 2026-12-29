from datetime import UTC, datetime
from uuid import UUID

import app.db.repositories.tasks as store
from app.core.principal import Principal
from app.core.runtime import Runtime
from app.db.models import Project, Task
from app.db.repositories.audit import notice
from app.db.repositories.ownership import owned
from app.db.repositories.tasks import add_task
from app.domain.exceptions import Fault, missing
from app.schemas.workspace.tasks import TaskAction, TaskInput

PUBLIC = ("policy_eval", "tool_plan")


def view(task: Task):
    return {
        "id": task.id,
        "kind": task.kind,
        "state": task.state,
        "attempts": task.attempts,
        "result": task.result,
        "goal": task.payload.get("goal", ""),
    }


async def create(rt: Runtime, user: Principal, body: TaskInput):
    if body.kind == "tool_plan" and not body.goal:
        raise Fault(422, "goal", "Informe o objetivo.")
    async with rt.db.begin() as db:
        if body.project_id:
            await owned(db, Project, user.id, body.project_id)
        task = Task(
            owner=user.id,
            project_id=body.project_id,
            kind=body.kind,
            state="pending",
            payload={"goal": body.goal},
        )
        add_task(db, task)
        await db.flush()
        notice(db, task, "task.created")
        return view(task)


async def history(rt: Runtime, user: Principal, project_id: UUID | None = None):
    async with rt.db() as db:
        rows = await store.list_public(db, user.id, project_id, PUBLIC)
        return [view(task) for task in rows]


async def audit(rt: Runtime, user: Principal, id: UUID):
    async with rt.db() as db:
        await owned(db, Task, user.id, id)
        rows = await store.events(db, user.id, id)
        return [dict(row) for row in rows.mappings()]


async def transition(rt: Runtime, user: Principal, id: UUID, body: TaskAction):
    transitions = {
        "approve": ({"pending"}, "queued"),
        "cancel": ({"queued", "pending", "running"}, "cancelled"),
        "resume": ({"cancelled", "failed"}, "queued"),
    }
    async with rt.db.begin() as db:
        task = await owned(db, Task, user.id, id, lock=True)
        if task.kind not in PUBLIC:
            raise missing()
        allowed, target = transitions[body.action]
        if task.state not in allowed:
            raise Fault(409, "transition", "Transição inválida.")
        if body.action == "resume":
            approved = await store.approval(db, user.id, task.id)
            if not approved:
                target = "pending"
        task.state = target
        task.lease = None
        task.available_at = datetime.now(UTC)
        if target == "queued":
            task.attempts = 0
        notice(db, task, "task." + body.action)
        return view(task)


async def maintenance(rt: Runtime, user: Principal):
    async with rt.db() as db:
        rows = await store.maintenance(db, user.id)
        return [dict(row) for row in rows.mappings()]


async def retry(rt: Runtime, user: Principal, id: UUID):
    async with rt.db.begin() as db:
        row = await owned(db, Task, user.id, id, lock=True)
        if row.kind not in ("capture", "cleanup") or row.state != "failed":
            raise Fault(409, "transition", "Tarefa indisponível para nova tentativa.")
        row.lease = None
        row.attempts = 0
        row.failure = None
        row.state = "queued"
        row.available_at = datetime.now(UTC)
        notice(db, row, "maintenance.retry")
        return {"state": row.state}
