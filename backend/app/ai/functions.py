"""Build Responses input for a trusted tool dispatcher. Never dispatch by reflection."""

import json
from collections.abc import Awaitable, Callable
from typing import Any


async def build_tool_outputs(
    event: dict[str, Any], run_tool: Callable[[str, dict[str, Any], str], Awaitable[str]]
) -> list[dict[str, str]]:
    calls = event.get("response", event).get("output", [])
    results = []
    for call in calls:
        if call.get("type") != "function_call":
            continue
        args = json.loads(call["arguments"])
        if not isinstance(args, dict):
            raise TypeError("Argumentos inválidos")
        output = await run_tool(call["name"], args, "function")
        results.append(
            {"type": "function_call_output", "call_id": call["call_id"], "output": output}
        )
    return results
