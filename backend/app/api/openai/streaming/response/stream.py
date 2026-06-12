from __future__ import annotations

from typing import Any, Awaitable, Callable, Dict, List, Optional, Union

from app.api.openai.allowed_tools import build_allowed_tools_choice
from app.api.openai.streaming.runtime import (
    OnEvent,
    ToolDispatch,
    ci_container_id,
    close_stream,
    emit_fence_event,
    event_type,
    event_value,
    function_call_id,
    function_call_name,
    run_dispatched_tool,
)
from app.api.openai.streaming.tool_outputs import submit_required_tool_outputs
from app.api.openai.tools.builder_tools import build_tools
from app.core.settings import settings

from app.api.openai.services.stream_tokenizer import FenceTokenizer


def _build_input_items(
    *,
    user_text: Optional[str],
    content_blocks: Optional[List[Dict[str, Any]]],
) -> List[Dict[str, Any]]:
    blocks = list(content_blocks or [])
    text = (user_text or "").strip()
    if not blocks:
        blocks.append({"type": "input_text", "text": text or " "})
    return [{"role": "user", "content": blocks}]


def _build_base_kwargs(
    *,
    input_items: List[Dict[str, Any]],
    model: Optional[str],
    tool_choice: str | Dict[str, Any],
    parallel_tool_calls: bool,
) -> Dict[str, Any]:
    return {
        "model": model or getattr(settings, "OPENAI_MODEL", "gpt-4.1"),
        "input": input_items,
        "stream": True,
        "tool_choice": tool_choice,
        "parallel_tool_calls": parallel_tool_calls,
    }


def _apply_optional_response_kwargs(
    kwargs: Dict[str, Any],
    *,
    system_instructions: Optional[str],
    final_tools: List[Dict[str, Any]],
    include: Optional[List[str]],
    previous_response_id: Optional[str],
    conversation: Optional[str],
    service_tier: Optional[str],
) -> None:
    if system_instructions:
        kwargs["instructions"] = system_instructions
    if final_tools:
        kwargs["tools"] = final_tools
    if include:
        kwargs["include"] = list(include)
    if previous_response_id:
        kwargs["previous_response_id"] = previous_response_id
    if conversation:
        kwargs["conversation"] = conversation
    tier = service_tier or getattr(settings, "SERVICE_TIER", None)
    if tier:
        kwargs["service_tier"] = tier


def _initial_stats() -> Dict[str, int]:
    return {
        "text_delta": 0,
        "block_open": 0,
        "block_delta_bytes": 0,
        "block_close": 0,
        "ack_tools": 0,
        "tool_calls": 0,
    }


async def stream_response(
    client,
    *,
    user_text: Optional[str] = None,
    content_blocks: Optional[List[Dict[str, Any]]] = None,
    system_instructions: Optional[str] = None,
    ci: bool = True,
    attachments: Optional[List[str]] = None,
    ci_container: Union[str, Dict[str, Any]] = "auto",
    ci_memory_limit: Optional[str] = None,
    web_search: bool = False,
    web_search_params: Optional[Dict[str, Any]] = None,
    file_search: bool = False,
    vector_store_ids: Optional[List[str]] = None,
    file_search_params: Optional[Dict[str, Any]] = None,
    image_generation: bool = False,
    image_generation_params: Optional[Dict[str, Any]] = None,
    mcp_tools: Optional[List[Dict[str, Any]]] = None,
    custom_tools: Optional[List[Dict[str, Any]]] = None,
    tools: Optional[List[Dict[str, Any]]] = None,
    tool_choice: str | Dict[str, Any] = "auto",
    parallel_tool_calls: bool = True,
    previous_response_id: Optional[str] = None,
    conversation: Optional[str] = None,
    model: Optional[str] = None,
    service_tier: Optional[str] = None,
    on_event: OnEvent | None = None,
    tool_dispatch: Optional[
        Callable[[str, Union[Dict[str, Any], str], str], Awaitable[str] | str]
    ] = None,
    allowed_tools: Optional[List[Union[str, Dict[str, Any]]]] = None,
    allowed_tools_mode: str = "auto",
    include: Optional[List[str]] = None,
):
    if tools is not None and custom_tools is None:
        custom_tools = tools

    if previous_response_id and conversation:
        raise ValueError("Use apenas previous_response_id ou conversation, nunca os dois ao mesmo tempo.")

    input_items = _build_input_items(user_text=user_text, content_blocks=content_blocks)
    final_tools, tool_index = build_tools(
        ci=ci,
        attachments=attachments,
        ci_container=ci_container,
        ci_memory_limit=ci_memory_limit,
        web_search=web_search,
        web_search_params=web_search_params,
        file_search=file_search,
        vector_store_ids=vector_store_ids,
        file_search_params=file_search_params,
        image_generation=image_generation,
        image_generation_params=image_generation_params,
        mcp_tools=mcp_tools,
        custom_tools=custom_tools,
    )

    kwargs = _build_base_kwargs(
        input_items=input_items,
        model=model,
        tool_choice=tool_choice,
        parallel_tool_calls=parallel_tool_calls,
    )
    _apply_optional_response_kwargs(
        kwargs,
        system_instructions=system_instructions,
        final_tools=final_tools,
        include=include,
        previous_response_id=previous_response_id,
        conversation=conversation,
        service_tier=service_tier,
    )

    allowed_tools_choice = build_allowed_tools_choice(
        allowed_tools=allowed_tools,
        tool_index=tool_index,
        mode=allowed_tools_mode,
    )
    if allowed_tools_choice:
        kwargs["tool_choice"] = allowed_tools_choice

    tokenizer = FenceTokenizer()
    func_args: Dict[str, Dict[str, str]] = {}
    stats = _initial_stats()

    async def run_tool(name: str, payload: Union[Dict[str, Any], str], kind: str) -> str:
        return await run_dispatched_tool(
            tool_dispatch if tool_dispatch is not None else None,
            name,
            payload,
            kind,
        )

    stream = await client.responses.create(**kwargs)
    try:
        async for ev in stream:
            et = event_type(ev)

            if et in ("response.output_text.delta", "response.text.delta"):
                chunk = event_value(ev, "delta", "") or event_value(ev, "text", "") or ""
                if on_event and chunk:
                    for fence_event in tokenizer.feed(chunk):
                        await emit_fence_event(
                            fence_event,
                            on_event=on_event,
                            stats=stats,
                        )
                continue

            if et in ("response.output_text.done", "response.text.done"):
                if on_event:
                    for fence_event in tokenizer.flush():
                        await emit_fence_event(
                            fence_event,
                            on_event=on_event,
                            stats=stats,
                        )
                    await on_event("text.done", {})
                continue

            if et in {
                "response.code_interpreter_call.in_progress",
                "response.code_interpreter_call.interpreting",
                "response.code_interpreter_call_code.delta",
                "response.code_interpreter_call_code.done",
                "response.code_interpreter_call.completed",
            }:
                await _emit_code_interpreter_event(et, ev, on_event)
                continue

            if et == "response.required_action":
                await submit_required_tool_outputs(
                    ev=ev,
                    stream=stream,
                    client=client,
                    run_tool=run_tool,
                    on_event=on_event,
                    stats=stats,
                )
                continue

            if et in (
                "response.function_call_arguments.delta",
                "response.function_call.arguments.delta",
            ):
                call_id = function_call_id(ev)
                name = function_call_name(ev)
                buf = func_args.setdefault(call_id, {"name": name or "", "args": ""})
                buf["args"] += str(event_value(ev, "delta", "") or "")
                if name and not buf["name"]:
                    buf["name"] = name
                continue

            if et in (
                "response.function_call_arguments.done",
                "response.function_call.arguments.done",
            ):
                call_id = function_call_id(ev)
                buf = func_args.get(call_id)
                if not buf:
                    if on_event:
                        await on_event(et, ev)
                    continue
                name = buf.get("name") or ""
                args_raw = buf.get("args") or ""
                func_args.pop(call_id, None)
                if on_event:
                    await on_event(et, {"name": name, "arguments": args_raw})
                continue

            if on_event:
                await on_event(et, ev)

    finally:
        if on_event:
            await on_event("stats.final", stats)
        await close_stream(stream)


async def _emit_code_interpreter_event(
    event_name: str,
    ev: Any,
    on_event: OnEvent | None,
) -> None:
    if not on_event:
        return

    payload = {
        "item_id": event_value(ev, "item_id"),
        "output_index": event_value(ev, "output_index"),
        "container_id": ci_container_id(ev),
    }
    if event_name == "response.code_interpreter_call_code.delta":
        payload["delta"] = event_value(ev, "delta", "")
        await on_event("ci.code.delta", payload)
        return
    if event_name == "response.code_interpreter_call.completed":
        payload["status"] = event_value(ev, "status")
        await on_event("ci.completed", payload)
        return

    mapped_name = {
        "response.code_interpreter_call.in_progress": "ci.in_progress",
        "response.code_interpreter_call.interpreting": "ci.interpreting",
        "response.code_interpreter_call_code.done": "ci.code.done",
    }.get(event_name)
    if mapped_name:
        await on_event(mapped_name, payload)


__all__ = ["OnEvent", "ToolDispatch", "stream_response"]
