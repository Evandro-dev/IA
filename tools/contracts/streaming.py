"""Generate synthetic streams through Orion, with persistence and SDK transport isolated."""

import json
from contextlib import ExitStack, aclosing
from types import SimpleNamespace as NS
from unittest.mock import MagicMock, patch
from uuid import UUID

import httpx2 as http
from app.core.config import settings
from app.core.principal import Principal
from app.core.runtime import Runtime
from app.domain.context import Context
from app.schemas.ai.responses import Turn
from app.services.ai import runs, stream
from openai import APIStatusError

ID = UUID("60b7e043-45ba-47d5-9bf5-000000000001")
RUN = UUID("60b7e043-45ba-47d5-9bf5-000000000002")
ERRORS = {
    "credentials": (401, "invalid_api_key"),
    "quota": (429, "insufficient_quota"),
    "rate_limit": (429, "rate_limit_exceeded"),
    "transient": (503, "server_error"),
}
EXPECTED = {
    "normal": ["ready", "ping", "activity", "delta", "completed"],
    "refusal": ["ready", "delta", "completed"],
    "recovery": ["ready", "recovery", "delta", "completed"],
    "partial": ["ready", "delta", "error"],
    "interrupted": ["ready", "error"],
    "incomplete": ["ready", "error"],
    "timeout": ["ready", "error"],
    **{name: ["ready", "error"] for name in ERRORS},
    "abort": ["ready"],
}


def synthetic_error(status, code):
    response = http.Response(
        status, request=http.Request("POST", "https://mock.invalid/v1/responses")
    )
    return APIStatusError("synthetic", response=response, body={"code": code})


async def example(case):
    chat = NS(id=ID, title="Exemplo", previous="ref", thread=None, container=None, removed_at=None)
    run = NS(
        id=RUN,
        conversation_id=ID,
        owner=ID,
        provider="mock",
        model="mock",
        status="running",
        input_tokens=1,
        output_tokens=2,
        estimated_microusd=None,
    )
    user = Principal(ID, RUN, MagicMock())
    rt = Runtime(cfg=settings, sessions=MagicMock(), cache=None, provider=MagicMock())
    body = Turn(request_id=RUN, text="Exemplo")

    async def source(*_args, **_kwargs):
        if case in ERRORS:
            raise synthetic_error(*ERRORS[case])
        if case == "timeout":
            raise TimeoutError
        if case == "interrupted":
            return
        if case == "incomplete":
            yield {"type": "response.incomplete", "response": {"status": "incomplete"}}
            return
        if case == "partial":
            yield {"type": "response.output_text.delta", "delta": "parcial"}
            raise synthetic_error(404, "previous_response_not_found")
        if case == "recovery" and chat.previous:
            raise synthetic_error(404, "previous_response_not_found")
        if case == "normal":
            yield {"type": "ping"}
            yield {"type": "response.output_item.done", "item": {"type": "web_search_call"}}
        if case == "refusal":
            yield {"type": "response.refusal.delta", "delta": "Recusa simulada"}
        else:
            yield {"type": "response.output_text.delta", "delta": "Ação 🌎"}
        yield {"type": "response.completed", "response": {"id": "synthetic", "output": []}}

    with ExitStack() as stack:

        def replace(module, name, **options):
            return stack.enter_context(patch.object(module, name, **options))

        replace(stream, "begin", return_value=(run, chat, [], Context([], "", "", 16000)))
        replace(stream, "events", new=source)
        replace(stream, "available")
        replace(stream, "record_response")
        clear = replace(stream, "clear_reference")
        reserve = replace(stream, "reserve_call")
        replace(runs, "owned", return_value=run)
        replace(runs.store, "lock_conversation", return_value=chat)
        replace(runs, "notice")
        replace(runs, "add_message")
        blocks = []
        async with aclosing(await stream.start_stream(rt, user, ID, body)) as response:
            async for chunk in response:
                blocks.append(chunk.decode("utf8"))
                if case == "abort":
                    break
    names = [
        "ping" if b.startswith(":") else b.splitlines()[0].removeprefix("event: ") for b in blocks
    ]
    code = None
    if names and names[-1] == "error":
        code = json.loads(blocks[-1].partition("data: ")[2]).get("code")
    status = {"completed": "done", "error": "failed", "ready": "cancelled"}[EXPECTED[case][-1]]
    expected_code = "expired" if case == "partial" else case if status == "failed" else None
    valid = (
        names == EXPECTED[case]
        and status == run.status
        and code == expected_code
        and clear.await_count == int(case == "recovery")
        and reserve.await_count == (0 if case == "abort" else 2 if case == "recovery" else 1)
    )
    return blocks, {
        "valid": valid,
        "events": names,
        "status": run.status,
        "code": code,
        "attempts": reserve.await_count,
    }


async def scenarios():
    frames, results = {}, {}
    for case in EXPECTED:
        frames[case], results[case] = await example(case)
    return frames, results
