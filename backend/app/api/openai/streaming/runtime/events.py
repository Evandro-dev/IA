from __future__ import annotations

import inspect
from typing import Any, Awaitable, Callable, Dict, Optional, Union

from app.api.openai.services.stream_tokenizer import FenceEvent

OnEvent = Callable[[str, Any], Awaitable[None]]
ToolDispatch = Callable[[str, Union[Dict[str, Any], str], str], Awaitable[str] | str]


def event_value(obj: Any, key: str, default: Any = None) -> Any:
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def event_type(obj: Any) -> str:
    return str(event_value(obj, "type", "") or "")


def ci_container_id(obj: Any) -> Optional[str]:
    cid = event_value(obj, "container_id")
    if cid:
        return str(cid)

    for key in ("code_interpreter_call", "call", "item"):
        inner = event_value(obj, key)
        if inner is None:
            continue
        cid = event_value(inner, "container_id")
        if cid:
            return str(cid)

    return None


async def emit_fence_event(
    ev: FenceEvent,
    *,
    on_event: Optional[OnEvent],
    stats: Dict[str, int],
) -> None:
    if not on_event:
        return
    if ev.type == "open":
        stats["block_open"] += 1
        await on_event(
            "block.open",
            {
                "block_id": ev.block_id,
                "language": ev.language or None,
            },
        )
        return
    if ev.type == "delta":
        stats["block_delta_bytes"] += len(ev.text or "")
        await on_event(
            "block.delta",
            {"block_id": ev.block_id, "delta": ev.text or ""},
        )
        return
    if ev.type == "close":
        stats["block_close"] += 1
        await on_event("block.close", {"block_id": ev.block_id})
        return
    if ev.type == "text":
        stats["text_delta"] += len(ev.text or "")
        await on_event("text.delta", {"delta": ev.text or ""})


async def run_dispatched_tool(
    tool_dispatch: Optional[ToolDispatch],
    name: str,
    payload: Union[Dict[str, Any], str],
    kind: str,
) -> str:
    if tool_dispatch is None:
        return "ok"
    result = tool_dispatch(name, payload, kind)
    if inspect.isawaitable(result):
        result = await result
    return str(result)


async def close_stream(stream: Any) -> None:
    try:
        close_fn = getattr(stream, "aclose", None)
        if close_fn:
            await close_fn()
            return

        close_fn = getattr(stream, "close", None)
        if close_fn:
            result = close_fn()
            if inspect.isawaitable(result):
                await result
    except Exception:
        pass


def function_call_id(ev: Any) -> str:
    return str(event_value(ev, "item_id") or event_value(ev, "call_id") or "call")


def function_call_name(ev: Any) -> Optional[str]:
    name = event_value(ev, "name")
    if name:
        return str(name)
    function = event_value(ev, "function")
    name = event_value(function, "name")
    return str(name) if name else None


__all__ = [
    "OnEvent",
    "ToolDispatch",
    "ci_container_id",
    "close_stream",
    "emit_fence_event",
    "event_type",
    "event_value",
    "function_call_id",
    "function_call_name",
    "run_dispatched_tool",
]
