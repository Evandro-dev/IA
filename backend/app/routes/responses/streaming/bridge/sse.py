from __future__ import annotations

import asyncio
import json
import logging
from typing import Any, AsyncGenerator, Awaitable, Callable, Dict, Optional

from fastapi.responses import StreamingResponse

from app.infra import format_sse, sse_response

from ...shared import SSE_PING_INTERVAL_S
from ..events import (
    build_completed_response_payload,
    build_metadata_payload,
    extract_annotation,
    extract_output_item,
    serialize_response_event,
)
from ..telemetry import TELEMETRY

OnEvent = Callable[[str, Any], Awaitable[None]]
ServiceRunner = Callable[[OnEvent], Awaitable[Any]]

logger = logging.getLogger(__name__)


def error_stream(title: str, message: str, status_code: int = 400) -> StreamingResponse:
    async def gen() -> AsyncGenerator[bytes, None]:
        yield format_sse("error", {"title": title, "message": message, "status": status_code})
        yield format_sse("closed", {"ok": False})

    return StreamingResponse(gen(), media_type="text/event-stream", status_code=status_code)


def create_sse_streaming_response(
    *,
    request_id: str,
    route_tag: str,
    ready_payload: Dict[str, Any],
    service_runner: ServiceRunner,
    initial_conversation_id: Optional[str] = None,
) -> StreamingResponse:
    async def gen() -> AsyncGenerator[bytes, None]:
        sse_queue: asyncio.Queue[bytes] = asyncio.Queue()
        response_id_val = None
        conversation_id_val = initial_conversation_id
        container_id_val = None
        text_done_received = False
        text_agg: list[str] = []
        failed = False
        completed_payload: Optional[Dict[str, Any]] = None
        output_items_by_id: Dict[str, Dict[str, Any]] = {}
        preserved_output_items_by_id: Dict[str, Dict[str, Any]] = {}
        pending_annotations: list[Dict[str, Any]] = []
        last_metadata_signature = ""
        tool_usage = {
            "code_interpreter_used": False,
            "web_search_used": False,
            "file_search_used": False,
        }

        def preserve_tool_output_items() -> None:
            for item in (completed_payload or {}).get("output_items") or []:
                if not isinstance(item, dict):
                    continue
                item_type = str(item.get("type") or "").strip().lower()
                if not item_type or item_type == "message":
                    continue
                item_id = str(item.get("id") or item.get("item_id") or "").strip()
                key = item_id or f"preserved:{item_type}:{len(preserved_output_items_by_id)}"
                preserved_output_items_by_id[key] = item

        def reset_visible_turn_state() -> None:
            nonlocal text_done_received, completed_payload, last_metadata_signature

            preserve_tool_output_items()
            text_done_received = False
            completed_payload = None
            text_agg.clear()
            output_items_by_id.clear()
            pending_annotations.clear()
            last_metadata_signature = ""

        async def tlog(event: str, payload: Dict[str, Any]):
            try:
                await TELEMETRY.emit(
                    event,
                    payload,
                    response_id=response_id_val,
                    request_id=request_id,
                    tags=[route_tag],
                )
            except Exception:
                pass

        async def pinger(q: asyncio.Queue[bytes]):
            try:
                while True:
                    await asyncio.sleep(SSE_PING_INTERVAL_S)
                    await q.put(b": ping\n\n")
            except asyncio.CancelledError:
                return

        async def emit_metadata_update(force: bool = False):
            nonlocal last_metadata_signature

            payload = build_metadata_payload(
                output_items=list(output_items_by_id.values()),
                annotations=pending_annotations,
                stream_text="".join(text_agg),
                reasoning=(completed_payload or {}).get("reasoning"),
                response_id=response_id_val,
                conversation_id=conversation_id_val,
                status=(completed_payload or {}).get("status"),
                model=(completed_payload or {}).get("model"),
            )

            signature = json.dumps(
                {
                    "sources": payload.get("sources") or [],
                    "generated_artifacts": payload.get("generated_artifacts") or [],
                    "activity": payload.get("activity") or [],
                    "annotations": payload.get("annotations") or [],
                },
                ensure_ascii=False,
                sort_keys=True,
            )

            if not force and signature == last_metadata_signature:
                return

            last_metadata_signature = signature
            try:
                await sse_queue.put(format_sse("metadata.update", payload))
            except Exception:
                pass
            await tlog(
                "metadata.update",
                {
                    "sources": len(payload.get("sources") or []),
                    "generated_artifacts": len(payload.get("generated_artifacts") or []),
                    "activity": len(payload.get("activity") or []),
                },
            )

        async def on_event(event: str, data: Any):
            nonlocal response_id_val, conversation_id_val, container_id_val, text_done_received, completed_payload

            if event == "auto_continue.reset":
                reset_visible_turn_state()

            if event in {
                "response.created",
                "response.in_progress",
                "response.completed",
                "response.failed",
                "response.incomplete",
            }:
                if event == "response.completed":
                    completed_payload = build_completed_response_payload(data)
                    for item in (completed_payload or {}).get("output_items") or []:
                        if not isinstance(item, dict):
                            continue
                        item_type = str(item.get("type") or "").strip().lower()
                        if item_type == "web_search_call":
                            tool_usage["web_search_used"] = True
                        elif item_type == "file_search_call":
                            tool_usage["file_search_used"] = True
                        elif "code_interpreter" in item_type:
                            tool_usage["code_interpreter_used"] = True
                lifecycle_payload = serialize_response_event(data)
                if lifecycle_payload:
                    data = lifecycle_payload
                    if lifecycle_payload.get("response_id"):
                        response_id_val = lifecycle_payload["response_id"]
                    if lifecycle_payload.get("conversation_id"):
                        conversation_id_val = lifecycle_payload["conversation_id"]

            if event in {"response.output_item.added", "response.output_item.done"}:
                item = extract_output_item(data)
                if item:
                    item_id = str(item.get("id") or item.get("item_id") or "").strip()
                    output_index = item.get("output_index")
                    key = item_id or f"output_index:{output_index if output_index is not None else len(output_items_by_id)}"
                    output_items_by_id[key] = item
                    item_type = str(item.get("type") or "").strip().lower()
                    if item_type == "web_search_call":
                        tool_usage["web_search_used"] = True
                    elif item_type == "file_search_call":
                        tool_usage["file_search_used"] = True
                    elif "code_interpreter" in item_type:
                        tool_usage["code_interpreter_used"] = True
                    await emit_metadata_update()

            if event == "response.output_text.annotation.added":
                annotation = extract_annotation(data)
                if annotation:
                    pending_annotations.append(annotation)
                    await emit_metadata_update()

            if isinstance(data, dict) and data.get("container_id"):
                container_id_val = data.get("container_id")
            if event in {"ci.in_progress", "ci.interpreting", "ci.code.delta", "ci.code.done", "ci.completed"}:
                tool_usage["code_interpreter_used"] = True

            if event == "text.delta":
                delta = data.get("delta", "")
                if delta:
                    text_agg.append(delta)
                    if pending_annotations:
                        await emit_metadata_update()
            elif event == "block.open":
                language = data.get("language") or ""
                text_agg.append(f"\n```{language}\n")
                if pending_annotations:
                    await emit_metadata_update()
            elif event == "block.delta":
                delta = data.get("delta", "")
                if delta:
                    text_agg.append(delta)
                    if pending_annotations:
                        await emit_metadata_update()
            elif event == "block.close":
                text_agg.append("\n```\n")
                if pending_annotations:
                    await emit_metadata_update()
            elif event == "text.done":
                text_done_received = True

            try:
                await sse_queue.put(format_sse(event, data))
            except Exception:
                pass

            await tlog(event, data if isinstance(data, dict) else {"detail": str(data)})

        await sse_queue.put(format_sse("ready", ready_payload))
        await tlog("ready", ready_payload)

        ping_task = asyncio.create_task(pinger(sse_queue))
        service_task = asyncio.create_task(service_runner(on_event))

        try:
            while True:
                get_task = asyncio.create_task(sse_queue.get())
                done, _ = await asyncio.wait(
                    [get_task, service_task],
                    return_when=asyncio.FIRST_COMPLETED,
                )

                if service_task in done:
                    get_task.cancel()
                    try:
                        service_task.result()
                    except asyncio.CancelledError:
                        raise
                    except Exception as exc:
                        logger.exception("Streaming service_runner failed")
                        failed = True
                        payload = {
                            "title": "Streaming failed",
                            "message": f"{type(exc).__name__}: {exc}",
                        }
                        yield format_sse("error", payload)
                        await tlog("error", payload)
                    break

                yield get_task.result()

            while not sse_queue.empty():
                yield await sse_queue.get()

        except asyncio.CancelledError:
            service_task.cancel()
            ping_task.cancel()
            raise
        finally:
            ping_task.cancel()

            if not failed:
                final_text = "".join(text_agg)
                merged_output_items = [
                    *preserved_output_items_by_id.values(),
                    *(
                        (completed_payload or {}).get("output_items")
                        or list(output_items_by_id.values())
                    ),
                ]
                final_metadata_payload = build_metadata_payload(
                    output_items=merged_output_items,
                    annotations=pending_annotations,
                    stream_text=final_text,
                    reasoning=(completed_payload or {}).get("reasoning"),
                    response_id=response_id_val,
                    conversation_id=conversation_id_val,
                    status=(completed_payload or {}).get("status"),
                    model=(completed_payload or {}).get("model"),
                )
                final_payload = {
                    "output_text": final_text,
                    "container_id": container_id_val,
                    "response_id": response_id_val,
                    "conversation_id": conversation_id_val,
                    "text_done": text_done_received,
                    "tool_usage": dict(tool_usage),
                }
                if completed_payload or output_items_by_id or pending_annotations:
                    await emit_metadata_update(force=True)
                if completed_payload:
                    final_payload.update(
                        {
                            "status": completed_payload.get("status"),
                            "model": completed_payload.get("model"),
                            "reasoning": completed_payload.get("reasoning"),
                            "output_items": final_metadata_payload.get("output_items") or [],
                            "annotations": final_metadata_payload.get("annotations") or [],
                            "sources": final_metadata_payload.get("sources") or [],
                            "generated_artifacts": final_metadata_payload.get("generated_artifacts") or [],
                            "activity": final_metadata_payload.get("activity") or [],
                        }
                    )

                yield format_sse("completed", final_payload)
                await tlog(
                    "completed",
                    {
                        "chars": len(final_text),
                        "response_id": response_id_val,
                        "conversation_id": conversation_id_val,
                    },
                )
                yield format_sse("closed", {"ok": True})
                await tlog("closed", {"ok": True})
            else:
                yield format_sse("closed", {"ok": False})
                await tlog("closed", {"ok": False})

    return sse_response(gen())


__all__ = ["OnEvent", "ServiceRunner", "error_stream", "create_sse_streaming_response"]
