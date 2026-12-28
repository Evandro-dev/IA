from uuid import UUID

from fastapi import APIRouter
from sqlalchemy import select

from app.ai.catalog import MODES
from app.api.streaming import ManagedStream
from app.auth import User, throttle
from app.core.dependencies import RT
from app.db.models import Conversation, Run
from app.domain.exceptions import missing
from app.schemas.ai.responses import FirstTurn, Turn
from app.services.stream import start_stream

router = APIRouter(tags=["ai"])


@router.get("/capabilities")
async def capabilities(rt: RT, user: User):
    cfg = rt.cfg
    return {
        "enabled": cfg.openai_enabled or cfg.simulated,
        "provider": "mock" if cfg.simulated else "openai" if cfg.openai_enabled else "disabled",
        "models": {mode: model.id for mode, (model, _) in MODES.items()},
        "web": cfg.openai_web_search,
        "code": cfg.openai_code_interpreter,
        "image": cfg.openai_image_generation,
        "file_search": bool(cfg.openai_vector_store_ids and user.identity.admin),
        "max_mb": cfg.max_upload_mb,
    }


@router.post(
    "/conversations/responses",
    response_class=ManagedStream,
    responses={200: {"content": {"text/event-stream": {}}}},
)
async def first(rt: RT, user: User, body: FirstTurn):
    await throttle(rt, f"responses:{user.id}", 10)
    return ManagedStream(
        await start_stream(rt, user, None, body),
        media_type="text/event-stream",
        headers={"X-Accel-Buffering": "no"},
    )


@router.get("/runs/{request_id}")
async def lookup(rt: RT, user: User, request_id: UUID):
    async with rt.db() as db:
        row = await db.scalar(select(Run).where(Run.owner == user.id, Run.request_id == request_id))
        if (
            not row
            or not row.conversation_id
            or await db.scalar(
                select(Conversation.removed_at).where(Conversation.id == row.conversation_id)
            )
        ):
            raise missing()
        return {"id": row.conversation_id, "state": row.status}


@router.post(
    "/conversations/{id}/responses",
    response_class=ManagedStream,
    responses={200: {"content": {"text/event-stream": {}}}},
)
async def respond(rt: RT, user: User, id: UUID, body: Turn):
    await throttle(rt, f"responses:{user.id}", 10)
    return ManagedStream(
        await start_stream(rt, user, id, body),
        media_type="text/event-stream",
        headers={"X-Accel-Buffering": "no"},
    )


@router.get("/runs")
async def usage(rt: RT, user: User):
    async with rt.db() as db:
        rows = await db.execute(
            select(
                Run.id,
                Run.created_at,
                Run.status,
                Run.model,
                Run.provider,
                Run.input_tokens,
                Run.output_tokens,
                Run.cached_tokens,
                Run.estimated_microusd,
            )
            .where(Run.owner == user.id)
            .order_by(Run.created_at.desc())
            .limit(100)
        )
        return [dict(row) for row in rows.mappings()]
