import asyncio
import json
from collections.abc import AsyncIterator
from contextlib import aclosing
from typing import Any
from uuid import UUID

from openai import APIStatusError, OpenAIError
from sqlalchemy import select

from app.ai.gateway import events, upstream
from app.ai.mock import simulated_events
from app.core.principal import Principal
from app.core.runtime import Runtime
from app.db.models import Account, Conversation, Session
from app.db.repositories.sessions import active
from app.domain.exceptions import Fault
from app.schemas.ai.responses import Turn
from app.services.ai.runs import begin, clear_reference, finish, record_response, reserve_call
from app.services.identity.sessions import unauthorized
from app.services.storage.transfers import prepare


def encode(name: str, data: dict[str, Any]) -> bytes:
    return f"event: {name}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n".encode()


async def available(rt: Runtime, id: UUID, user: Principal):
    async with rt.db() as db:
        if not await db.scalar(
            select(Session.id)
            .join(Account, Session.owner == Account.id)
            .where(Session.id == user.session, Session.owner == user.id, *active(rt.cfg))
        ):
            raise unauthorized()
        if not await db.scalar(
            select(Conversation.id).where(
                Conversation.id == id,
                Conversation.owner == user.id,
                Conversation.removed_at.is_(None),
            )
        ):
            raise Fault(404, "removed", "Conversa excluída.")


async def heartbeat(source: AsyncIterator[dict[str, Any]], rt: Runtime, id: UUID, user: Principal):
    loop = asyncio.get_running_loop()
    check = loop.time() + 1
    ping = loop.time() + 12
    pending = asyncio.ensure_future(anext(source, None))
    try:
        while True:
            done, _ = await asyncio.wait([pending], timeout=1)
            if loop.time() >= check:
                await available(rt, id, user)
                check = loop.time() + 1
            if not done:
                if loop.time() >= ping:
                    yield {"type": "ping"}
                    ping = loop.time() + 12
                continue
            event = pending.result()
            if event is None:
                break
            yield event
            pending = asyncio.ensure_future(anext(source, None))
    finally:
        pending.cancel()
        await asyncio.gather(pending, return_exceptions=True)


async def start_stream(rt: Runtime, user: Principal, id: UUID | None, body: Turn):
    run, chat, files, context = await begin(rt, user, id, body)

    async def generate():
        text: list[str] = []
        items: list[dict[str, Any]] = []
        final = False
        try:
            yield encode(
                "ready",
                {
                    "id": str(run.id),
                    "model": run.model,
                    "conversation_id": str(chat.id),
                    "title": chat.title,
                    "provider": run.provider,
                },
            )
            async with asyncio.timeout(rt.cfg.openai_timeout_s):
                for attempt in range(2):
                    await available(rt, chat.id, user)
                    if not rt.cfg.simulated:
                        await reserve_call(rt, user)
                        if attempt == 0 and files:
                            await prepare(rt, files)
                            await available(rt, chat.id, user)
                    response = None
                    try:
                        source = (
                            simulated_events(body, context, files)
                            if rt.cfg.simulated
                            else events(
                                rt.ai,
                                rt.cfg,
                                body,
                                chat,
                                files,
                                context,
                                continuing=attempt > 0 and bool(items),
                            )
                        )
                        async with (
                            aclosing(source),
                            aclosing(heartbeat(source, rt, chat.id, user)) as stream,
                        ):
                            async for event in stream:
                                kind = event["type"]
                                if kind == "mock.processing":
                                    yield encode(
                                        "activity", {"type": "Processando simulação local…"}
                                    )
                                elif kind == "ping":
                                    yield b": ping\n\n"
                                elif kind in {
                                    "response.output_text.delta",
                                    "response.refusal.delta",
                                }:
                                    text.append(event["delta"])
                                    yield encode("delta", {"text": event["delta"]})
                                elif kind == "response.output_item.done":
                                    item = event.get("item", {})
                                    if item.get("type") in {
                                        "web_search_call",
                                        "code_interpreter_call",
                                        "file_search_call",
                                        "image_generation_call",
                                    }:
                                        yield encode(
                                            "activity",
                                            {"type": item["type"], "code": item.get("code", "")},
                                        )
                                elif kind in {
                                    "response.completed",
                                    "response.failed",
                                    "response.incomplete",
                                }:
                                    response = event["response"]
                                    await record_response(rt, run, response, body)
                                    if kind != "response.completed":
                                        code = (response.get("error") or {}).get("code")
                                        if code == "insufficient_quota":
                                            raise Fault(402, "quota", "Saldo insuficiente na API.")
                                        raise Fault(502, "incomplete", "Resposta incompleta.")
                                elif kind == "error":
                                    raise Fault(502, "provider", "Falha na geração.")
                    except APIStatusError as exc:
                        if (
                            attempt == 0
                            and not text
                            and not items
                            and not response
                            and (
                                (chat.previous and exc.code == "previous_response_not_found")
                                or (chat.thread and exc.code == "conversation_not_found")
                            )
                        ):
                            chat.previous = chat.thread = chat.container = None
                            await clear_reference(rt, chat)
                            yield encode(
                                "recovery",
                                {
                                    "message": "Contexto remoto expirado. Recuperando o histórico local."
                                },
                            )
                            continue
                        raise
                    if not response:
                        raise Fault(502, "interrupted", "Fluxo interrompido.")
                    items.extend(response.get("output", []))
                    if (
                        not text
                        and body.code
                        and rt.cfg.openai_auto_continue
                        and attempt == 0
                        and any(i.get("type") == "code_interpreter_call" for i in items)
                    ):
                        chat.previous = response["id"]
                        continue
                    await available(rt, chat.id, user)
                    details = await finish(
                        rt, run, "done", response=response, text="".join(text), items=items
                    )
                    final = True
                    if details.get("removed"):
                        yield encode("error", {"code": "removed", "message": "Conversa excluída."})
                        break
                    yield encode("completed", details)
                    break
        except (OpenAIError, TimeoutError, Fault, ValueError, KeyError, OSError) as exc:
            fault = upstream(exc)
            await finish(rt, run, "failed")
            final = True
            yield encode("error", {"message": fault.message, "code": fault.code})
        finally:
            if not final:
                await asyncio.shield(finish(rt, run, "cancelled"))

    return generate()
