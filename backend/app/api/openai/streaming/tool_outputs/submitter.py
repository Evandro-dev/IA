from __future__ import annotations

import json
from typing import Any, Awaitable, Callable, Dict, List, Optional, Union

from ..runtime import OnEvent, event_value

RunTool = Callable[[str, Union[Dict[str, Any], str], str], Awaitable[str]]


def _json_args(raw: Any) -> Dict[str, Any]:
    if isinstance(raw, dict):
        return raw
    text = str(raw or "")
    if not text:
        return {}
    try:
        parsed = json.loads(text)
    except Exception:
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _tool_call_id(tool_call: Any) -> Optional[str]:
    value = (
        event_value(tool_call, "id")
        or event_value(tool_call, "tool_call_id")
        or event_value(tool_call, "call_id")
    )
    return str(value) if value else None


def _required_action_response(ev: Any) -> Any:
    return event_value(ev, "response")


def _tool_calls_from_event(ev: Any) -> List[Any]:
    response = _required_action_response(ev)
    required_action = event_value(response, "required_action")
    if event_value(required_action, "type") != "submit_tool_outputs":
        return []
    submit_tool_outputs = event_value(required_action, "submit_tool_outputs")
    calls = event_value(submit_tool_outputs, "tool_calls", []) or []
    return calls if isinstance(calls, list) else []


async def _tool_output_from_call(tool_call: Any, run_tool: RunTool) -> Optional[Dict[str, str]]:
    tool_call_id = _tool_call_id(tool_call)
    if not tool_call_id:
        return None

    function = event_value(tool_call, "function")
    function_name = event_value(function, "name")
    if function_name:
        result = await run_tool(
            str(function_name),
            _json_args(event_value(function, "arguments", "")),
            "function",
        )
        return {"tool_call_id": tool_call_id, "output": str(result)}

    tool_type = event_value(tool_call, "type")
    custom_input = event_value(tool_call, "input")
    if tool_type in {"custom", "custom_tool_call"} or custom_input is not None:
        name = str(event_value(tool_call, "name", "") or "custom_tool")
        result = await run_tool(name, str(custom_input or ""), "custom")
        return {"tool_call_id": tool_call_id, "output": str(result)}

    return {"tool_call_id": tool_call_id, "output": "ok"}


async def build_tool_outputs(ev: Any, run_tool: RunTool) -> List[Dict[str, str]]:
    outputs: List[Dict[str, str]] = []
    for tool_call in _tool_calls_from_event(ev):
        output = await _tool_output_from_call(tool_call, run_tool)
        if output:
            outputs.append(output)
    return outputs


async def submit_required_tool_outputs(
    *,
    ev: Any,
    stream: Any,
    client: Any,
    run_tool: RunTool,
    on_event: Optional[OnEvent],
    stats: Dict[str, int],
) -> None:
    tool_calls = _tool_calls_from_event(ev)
    stats["tool_calls"] += len(tool_calls)
    if not tool_calls:
        return

    outputs = await build_tool_outputs(ev, run_tool)
    if not outputs:
        return

    try:
        if hasattr(stream, "send_tool_outputs"):
            await stream.send_tool_outputs(tool_outputs=outputs)
        else:
            response = _required_action_response(ev)
            await client.responses.submit_tool_outputs(
                response_id=event_value(response, "id"),
                tool_outputs=outputs,
            )
        stats["ack_tools"] += len(outputs)
    except Exception as exc:
        if on_event:
            await on_event(
                "error",
                {
                    "title": "Tool output failed",
                    "detail": f"{exc}",
                },
            )


__all__ = [
    "build_tool_outputs",
    "submit_required_tool_outputs",
]
