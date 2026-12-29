from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app.ai.catalog import MODES
from app.ai.gateway import check_tools
from app.ai.metadata import build_metadata_payload
from app.core.principal import Principal
from app.core.runtime import Runtime
from app.db.models import Audit, Conversation, Message, Project, Resource, Run, Task
from app.db.repositories.audit import notice
from app.db.repositories.ownership import idle, owned
from app.domain.exceptions import Fault, missing
from app.schemas.ai.responses import FirstTurn, Turn
from app.services.ai.context import build
from app.services.identity.sessions import locked
from app.services.storage.objects import expired, local_file, sample
from app.services.workspace.records import purge


async def reserve_call(rt: Runtime, user: Principal):
    async with rt.db.begin() as db:
        _, session = await locked(db, rt.cfg, user.id, user.session)
        if session.calls >= rt.cfg.openai_max_calls_per_session:
            raise Fault(429, "budget", "Limite de chamadas da sessão atingido.")
        session.calls += 1


async def begin(rt: Runtime, user: Principal, id: UUID | None, body: Turn):
    check_tools(rt.cfg, body, user.identity.admin)
    async with rt.db.begin() as db:
        await locked(db, rt.cfg, user.id, user.session)
        if id is None and isinstance(body, FirstTurn):
            if body.project_id:
                await owned(db, Project, user.id, body.project_id)
            chat = Conversation(
                owner=user.id, title=(body.text or "Anexo")[:120], project_id=body.project_id
            )
            db.add(chat)
            await db.flush()
            id = chat.id
        elif id is not None:
            chat = await owned(db, Conversation, user.id, id, lock=True)
            await idle(db, id)
        else:
            raise missing()
        if await db.scalar(
            select(Audit.id).where(
                Audit.owner == user.id,
                Audit.target == body.request_id,
                Audit.event == "request.deleted",
            )
        ):
            raise missing()
        if await db.scalar(
            select(Run.id).where(Run.owner == user.id, Run.request_id == body.request_id)
        ):
            raise Fault(409, "duplicate", "Solicitação já registrada.")
        files = []
        for key in sorted(body.attachments):
            item = await owned(db, Resource, user.id, key, lock=True)
            if (
                item.kind != "file"
                or item.deleting
                or item.conversation_id not in (None, id)
                or expired(item)
            ):
                raise missing()
            if item.saved or item.project_id:
                if not item.digest or (item.project_id and item.project_id != chat.project_id):
                    raise missing()
                copy = local_file(rt.cfg, user.id, item.name, item.mime, id)
                copy.digest, copy.size = item.digest, item.size
                db.add(copy)
                await db.flush()
                item = copy
            item.conversation_id = id
            if item.digest:
                item.expires_at = None
            files.append(item)
        if sum(f.size for f in files) > rt.cfg.max_upload_mb * 1024**2:
            raise Fault(413, "size", "Os anexos excedem o limite por tarefa.")
        if not body.text and files and isinstance(body, FirstTurn):
            chat.title = files[0].name[:120]
        if rt.provider is None and not rt.cfg.simulated:
            raise Fault(503, "ai_disabled", "OpenAI indisponivel.")
        summary = await build(db, chat, body, rt.cfg, files)
        run = Run(
            owner=user.id,
            conversation_id=id,
            model="mock" if rt.cfg.simulated else MODES[body.mode][0].id,
            provider="mock" if rt.cfg.simulated else "openai",
            request_id=body.request_id,
            status="running",
        )
        chat.updated_at = datetime.now(UTC)
        db.add(run)
        await db.flush()
        db.add(
            Message(
                conversation_id=id,
                run_id=run.id,
                role="user",
                text=body.text,
                details={"files": [{"id": str(f.id), "name": f.name} for f in files]},
            )
        )
        await db.flush()
        notice(db, run, "run.started")
    return run, chat, files, summary


async def record_response(rt: Runtime, run: Run, response: dict[str, Any], body: Turn):
    usage = response.get("usage") or {}
    details = usage.get("input_tokens_details", {})
    tokens, out = usage.get("input_tokens", 0), usage.get("output_tokens", 0)
    cached = details.get("cached_tokens", 0)
    cost = MODES[body.mode][0].estimate(tokens, cached, details.get("cache_write_tokens", 0), out)
    async with rt.db.begin() as db:
        current = await owned(db, Run, run.owner, run.id, lock=True)
        current.input_tokens += tokens
        current.output_tokens += out
        current.cached_tokens += cached
        if usage:
            current.estimated_microusd = (current.estimated_microusd or 0) + cost
        if response.get("id"):
            db.add(
                Resource(
                    owner=run.owner,
                    conversation_id=run.conversation_id,
                    kind="response",
                    remote=response["id"],
                    name="response",
                    mime="",
                    size=0,
                )
            )


async def finish(
    rt: Runtime,
    run: Run,
    status: str,
    *,
    response: dict[str, Any] | None = None,
    text: str = "",
    items: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    details: dict[str, Any] = {}
    async with rt.db.begin() as db:
        current = await owned(db, Run, run.owner, run.id, lock=True)
        if current.status != "running":
            return details
        current.status = status
        current.finished_at = datetime.now(UTC)
        notice(db, current, "run." + status)
        chat = await db.scalar(
            select(Conversation)
            .where(Conversation.id == run.conversation_id, Conversation.owner == run.owner)
            .with_for_update()
        )
        if not chat:
            return details
        if chat.removed_at:
            await db.flush()
            await purge(db, chat)
            return {"removed": True}
        if not response or not run.conversation_id:
            return details
        if not rt.cfg.simulated:
            chat.previous = response["id"] if not chat.thread else None
        chat.updated_at = datetime.now(UTC)
        outputs = items or []
        meta = build_metadata_payload(output_items=outputs, stream_text=text)
        details = {
            "sources": meta["sources"],
            "analysis": [
                {
                    "code": str(i.get("code") or "")[:20000],
                    "status": str(i.get("status") or "completed"),
                }
                for i in outputs
                if i.get("type") == "code_interpreter_call"
            ],
            "activity": meta["activity"],
            "annotations": meta["annotations"],
            "model": current.model,
            "input": current.input_tokens,
            "output": current.output_tokens,
            "estimated_microusd": current.estimated_microusd,
            "files": [],
        }

        async def track(kind: str, remote: str, name: str, parent: str | None = None):
            statement = insert(Resource).values(
                owner=run.owner,
                conversation_id=chat.id,
                kind=kind,
                remote=remote,
                name=name[:180],
                parent=parent,
                mime="application/octet-stream",
                size=0,
            )
            resource = await db.scalar(statement.on_conflict_do_nothing().returning(Resource.id))
            if resource and kind in {"artifact", "image"} and rt.cfg.objects_dir:
                db.add(
                    Task(
                        owner=run.owner,
                        kind="capture",
                        state="queued",
                        payload={"resource": str(resource)},
                    )
                )
            if not resource:
                resource = await db.scalar(
                    select(Resource.id).where(
                        Resource.owner == run.owner,
                        Resource.conversation_id == chat.id,
                        Resource.kind == kind,
                        Resource.remote == remote,
                    )
                )
            if resource and kind != "container":
                details["files"].append({"id": str(resource), "name": name})

        if rt.cfg.simulated:
            details["simulated"] = True
            if response.get("mock") == "/artefato" and rt.cfg.objects_dir:
                example = await sample(db, rt.cfg, run.owner, chat.id)
                details["files"].append({"id": str(example.id), "name": example.name})
            if response.get("mock") == "/fontes":
                details["sources"] = [
                    {"label": "Fonte simulada", "snippet": "Exemplo local, sem pesquisa externa."}
                ]
        containers = set()
        for item in outputs:
            if item.get("type") == "image_generation_call" and item.get("id"):
                await track("image", item["id"], "imagem.png", response["id"])
            if item.get("type") == "code_interpreter_call" and item.get("container_id"):
                chat.container = item["container_id"]
                containers.add(chat.container)
                await track("container", item["container_id"], "container")
        for artifact in meta["generated_artifacts"]:
            parent = artifact.get("container_id")
            if (
                artifact.get("file_id")
                and parent
                and (parent in containers or parent == chat.container)
            ):
                await track(
                    "artifact", artifact["file_id"], artifact.get("filename") or "resultado", parent
                )
        db.add(
            Message(
                conversation_id=chat.id, run_id=run.id, role="assistant", text=text, details=details
            )
        )
    return details


async def clear_reference(rt: Runtime, chat: Conversation):
    async with rt.db.begin() as db:
        row = await owned(db, Conversation, chat.owner, chat.id, lock=True)
        row.previous = row.thread = row.container = None
        notice(db, row, "context.recovered")
