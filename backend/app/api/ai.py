from uuid import UUID

from fastapi import APIRouter

import app.services.ai.usage as use_cases
from app.ai.catalog import MODES
from app.api.streaming import ManagedStream
from app.core.dependencies import RT, User
from app.core.rate_limit import throttle
from app.schemas.ai.responses import FirstTurn, Turn
from app.services.ai.stream import start_stream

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
    return await use_cases.lookup(rt, user, request_id)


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
    return await use_cases.usage(rt, user)
