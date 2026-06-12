from __future__ import annotations

import uuid
from typing import Dict

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse

from app.api.deps import get_openai_client
from app.api.openai.streaming import stream_response
from app.api.openai.tools.web_search import SEARCH_CONTEXT_SIZES
from app.core.settings import settings

from ...shared import DEFAULT_MODEL, DEFAULT_RESPONSE_INCLUDE
from ..auto_continue import (
    CODE_INTERPRETER_AUTO_CONTINUE_INPUT,
    run_with_code_interpreter_auto_continue,
)
from ..recovery import run_turn_with_continuation_recovery
from ...code_interpreter import resolve_code_interpreter_runtime
from ...web_search import (
    extract_search_policy_text,
    infer_web_search_policy,
    should_infer_web_search_policy,
)
from ...shared import ContinueBody
from ...streaming.bridge import create_sse_streaming_response
from ...shared import dedup_string_list, normalize_instructions

router = APIRouter(prefix="/api/ai", tags=["ai"])


@router.post("/continue")
async def continue_response(
    request: Request,
    payload: ContinueBody,
    client=Depends(get_openai_client),
) -> StreamingResponse:
    request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex

    previous_id = (payload.previous_response_id or "").strip() or None
    conv_id = (payload.conversation_id or "").strip() or None

    if previous_id and conv_id:
        raise HTTPException(
            status_code=422,
            detail="Use apenas previous_response_id ou conversation_id por requisição.",
        )
    if not previous_id and not conv_id:
        raise HTTPException(
            status_code=422,
            detail="Envie previous_response_id ou conversation_id.",
        )

    file_ids = dedup_string_list(payload.file_ids)
    vector_store_ids = dedup_string_list(payload.vector_store_ids) or dedup_string_list(
        getattr(settings, "OPENAI_VECTOR_STORE_IDS", [])
    )
    allowed_tools = dedup_string_list(payload.allowed_tools)

    effective_web_search = (
        getattr(settings, "OPENAI_ENABLE_WEB_SEARCH", True)
        if payload.web_search is None
        else payload.web_search
    )
    effective_file_search = (
        getattr(settings, "OPENAI_ENABLE_FILE_SEARCH", True)
        if payload.file_search is None
        else payload.file_search
    ) and bool(vector_store_ids)
    effective_image_generation = (
        getattr(settings, "OPENAI_ENABLE_IMAGE_GENERATION", False)
        if payload.image_generation is None
        else payload.image_generation
    )
    current_input_text = extract_search_policy_text(payload.input)
    web_search_policy_context = str(
        payload.search_policy_context or payload.ci_policy_context or ""
    ).strip() or None
    ci_runtime_policy_context = str(
        payload.ci_policy_context or payload.search_policy_context or ""
    ).strip() or None
    inferred_policy = None

    normalized_search_context_size = str(payload.search_context_size or "").strip().lower() or None

    web_search_params: Dict[str, object] = {}
    if normalized_search_context_size and normalized_search_context_size not in SEARCH_CONTEXT_SIZES:
        raise HTTPException(
            status_code=422,
            detail="search_context_size deve ser um de: low, medium, high.",
        )
    if normalized_search_context_size:
        web_search_params["search_context_size"] = normalized_search_context_size
    if payload.user_location:
        web_search_params["user_location"] = dict(payload.user_location)

    if should_infer_web_search_policy(
        web_search_enabled=effective_web_search,
        allowed_tools=allowed_tools,
        search_context_size=normalized_search_context_size,
        user_text=current_input_text,
        context_text=web_search_policy_context,
    ):
        inferred_policy = await infer_web_search_policy(
            client,
            user_text=current_input_text,
            context_text=web_search_policy_context,
            model=payload.model or DEFAULT_MODEL,
        )

        if not normalized_search_context_size and inferred_policy.get("search_context_size"):
            web_search_params["search_context_size"] = inferred_policy["search_context_size"]

        allowed_domains = inferred_policy.get("allowed_domains") or []
        if allowed_domains:
            web_search_params["filters"] = {"allowed_domains": allowed_domains}

    file_search_params: Dict[str, object] = {}
    if payload.file_search_max_num_results is not None:
        file_search_params["max_num_results"] = payload.file_search_max_num_results

    system_instructions = normalize_instructions(payload.instructions)

    mcp_tools = [dict(item) for item in (payload.mcp_tools or []) if isinstance(item, dict)] or None
    custom_tools = [dict(item) for item in (payload.custom_tools or []) if isinstance(item, dict)] or None
    image_generation_params = dict(payload.image_generation_params or {}) or None
    ci_runtime = await resolve_code_interpreter_runtime(
        client,
        ci_enabled=payload.ci,
        file_ids=file_ids,
        previous_container_id=payload.ci_container_id,
        explicit_memory_limit=payload.ci_memory_limit,
        user_text=current_input_text,
        context_text=ci_runtime_policy_context,
        model=payload.model or DEFAULT_MODEL,
    )

    def make_service_runner():
        async def run(on_event):
            continuation_recovery_state = {"did_retry_fresh": False}

            async def run_turn(
                turn_on_event,
                previous_response_id_override,
                auto_continue_attempt,
                ci_container_override,
            ):
                is_auto_continue_turn = auto_continue_attempt > 0
                requested_previous_id = previous_response_id_override or previous_id
                requested_conversation_id = None if is_auto_continue_turn else conv_id

                async def invoke_turn(turn_previous_id, turn_conversation_id):
                    await stream_response(
                        client,
                        user_text=CODE_INTERPRETER_AUTO_CONTINUE_INPUT if is_auto_continue_turn else None,
                        content_blocks=None if is_auto_continue_turn else payload.input,
                        system_instructions=system_instructions,
                        ci=payload.ci,
                        attachments=None if is_auto_continue_turn else ci_runtime.get("ci_attachments"),
                        ci_container=ci_container_override or ci_runtime.get("ci_container", "auto"),
                        ci_memory_limit=ci_runtime.get("ci_memory_limit"),
                        web_search=effective_web_search,
                        web_search_params=web_search_params or None,
                        file_search=effective_file_search,
                        vector_store_ids=vector_store_ids or None,
                        file_search_params=file_search_params or None,
                        image_generation=effective_image_generation,
                        image_generation_params=image_generation_params,
                        mcp_tools=mcp_tools,
                        custom_tools=custom_tools,
                        previous_response_id=turn_previous_id,
                        conversation=turn_conversation_id,
                        model=payload.model or DEFAULT_MODEL,
                        parallel_tool_calls=payload.parallel_tool_calls,
                        tool_choice="auto",
                        allowed_tools=allowed_tools or None,
                        allowed_tools_mode=payload.allowed_tools_mode,
                        include=list(DEFAULT_RESPONSE_INCLUDE),
                        on_event=turn_on_event,
                    )

                await run_turn_with_continuation_recovery(
                    on_event=turn_on_event,
                    invoke_turn=invoke_turn,
                    previous_response_id=requested_previous_id,
                    conversation_id=requested_conversation_id,
                    allow_recovery=not is_auto_continue_turn,
                    recovery_state=continuation_recovery_state,
                )

            await run_with_code_interpreter_auto_continue(
                on_event=on_event,
                run_turn=run_turn,
            )

        return run

    return create_sse_streaming_response(
        request_id=request_id,
        route_tag="route:continue",
        ready_payload={
            "ok": True,
            "ci": payload.ci,
            "model": payload.model or DEFAULT_MODEL,
            "files": len(file_ids),
            "previous_response_id": previous_id,
            "conversation_id": conv_id,
        },
        service_runner=make_service_runner(),
        initial_conversation_id=conv_id,
    )
