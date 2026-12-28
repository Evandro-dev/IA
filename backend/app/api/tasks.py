from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter
from sqlalchemy import select, true

from app.auth import User
from app.core.dependencies import RT
from app.db.models import Audit, Project, Task
from app.db.repositories.audit import notice
from app.db.repositories.ownership import owned
from app.domain.exceptions import Fault, missing
from app.schemas.workspace.tasks import TaskAction, TaskInput

router = APIRouter(prefix="/tasks", tags=["tasks"])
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


@router.post("", status_code=201)
async def create(rt: RT, user: User, body: TaskInput):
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
        db.add(task)
        await db.flush()
        notice(db, task, "task.created")
        return view(task)


@router.get("")
async def history(rt: RT, user: User, project_id: UUID | None = None):
    async with rt.db() as db:
        rows = await db.scalars(
            select(Task)
            .where(
                Task.owner == user.id,
                Task.kind.in_(PUBLIC),
                Task.project_id == project_id if project_id else true(),
            )
            .order_by(Task.created_at.desc())
            .limit(50)
        )
        return [view(task) for task in rows]


@router.get("/{id}/events")
async def audit(rt: RT, user: User, id: UUID):
    async with rt.db() as db:
        await owned(db, Task, user.id, id)
        rows = await db.execute(
            select(Audit.created_at, Audit.event)
            .where(Audit.owner == user.id, Audit.target == id)
            .order_by(Audit.created_at)
        )
        return [dict(row) for row in rows.mappings()]


@router.patch("/{id}")
async def transition(rt: RT, user: User, id: UUID, body: TaskAction):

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
            approved = await db.scalar(
                select(Audit.id).where(
                    Audit.owner == user.id, Audit.target == task.id, Audit.event == "task.approve"
                )
            )
            if not approved:
                target = "pending"
        task.state = target
        task.lease = None
        task.available_at = datetime.now(UTC)
        if target == "queued":
            task.attempts = 0
        notice(db, task, "task." + body.action)
        return view(task)


@router.get("/maintenance")
async def maintenance(rt: RT, user: User):
    async with rt.db() as db:
        rows = await db.execute(
            select(Task.id, Task.kind, Task.state, Task.failure, Task.attempts, Task.created_at)
            .where(
                Task.owner == user.id, Task.kind.in_(("capture", "cleanup")), Task.state != "done"
            )
            .order_by(Task.created_at)
            .limit(100)
        )
        return [dict(row) for row in rows.mappings()]


@router.post("/maintenance/{id}/retry")
async def retry(rt: RT, user: User, id: UUID):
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
