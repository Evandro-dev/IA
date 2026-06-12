from __future__ import annotations

import uuid
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import JSONResponse, StreamingResponse

from app.api.deps import get_openai_client
from app.api.openai.streaming import stream_response
from app.api.openai.tools.web_search import SEARCH_CONTEXT_SIZES
from app.core.settings import settings

from ...attachments import build_content_blocks, split_input_files
from ...continuation.auto_continue import (
    CODE_INTERPRETER_AUTO_CONTINUE_INPUT,
    run_with_code_interpreter_auto_continue,
)
from ...continuation.recovery import run_turn_with_continuation_recovery
from ...code_interpreter import resolve_code_interpreter_runtime
from ...shared import DEFAULT_MODEL, DEFAULT_RESPONSE_INCLUDE
from ...web_search import (
    infer_web_search_policy,
    should_infer_web_search_policy,
)
from ..bridge import create_sse_streaming_response, error_stream
from ...shared import build_user_location, parse_csv_list, resolve_vector_store_ids

router = APIRouter(prefix="/api/ai", tags=["ai"])


@router.post("/conversation")
async def create_conversation(client=Depends(get_openai_client)) -> JSONResponse:
    conv = await client.conversations.create()
    return JSONResponse({"conversation_id": getattr(conv, "id", None)})


@router.get("/stream")
async def stream_response_route(
    request: Request,
    input: str = Query("", alias="input"),
    file_ids_qs: Optional[str] = Query(None, alias="file_ids"),
    previous_response_id: Optional[str] = Query(None, alias="previous_response_id"),
    conversation_id: Optional[str] = Query(None, alias="conversation_id"),
    model: str = Query(DEFAULT_MODEL),
    ci: bool = Query(True, alias="ci"),
    ci_container_id: Optional[str] = Query(None, alias="ci_container_id"),
    ci_memory_limit: Optional[str] = Query(None, alias="ci_memory_limit"),
    ci_policy_context: Optional[str] = Query(None, alias="ci_policy_context"),
    web_search: bool = Query(getattr(settings, "OPENAI_ENABLE_WEB_SEARCH", True), alias="web_search"),
    search_context_size: Optional[str] = Query(None, alias="search_context_size"),
    search_policy_context: Optional[str] = Query(None, alias="search_policy_context"),
    user_location_city: Optional[str] = Query(None, alias="user_location_city"),
    user_location_country: Optional[str] = Query(None, alias="user_location_country"),
    user_location_region: Optional[str] = Query(None, alias="user_location_region"),
    user_location_timezone: Optional[str] = Query(None, alias="user_location_timezone"),
    file_search: Optional[bool] = Query(None, alias="file_search"),
    vector_store_ids_qs: Optional[str] = Query(None, alias="vector_store_ids"),
    file_search_max_num_results: Optional[int] = Query(None, alias="file_search_max_num_results"),
    allowed_tools_qs: Optional[str] = Query(None, alias="allowed_tools"),
    allowed_tools_mode: str = Query("auto", alias="allowed_tools_mode"),
    image_generation: bool = Query(
        getattr(settings, "OPENAI_ENABLE_IMAGE_GENERATION", False),
        alias="image_generation",
    ),
    client=Depends(get_openai_client),
) -> StreamingResponse:
    request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex

    previous_id = (previous_response_id or "").strip() or None
    conv_id = (conversation_id or "").strip() or None

    if previous_id and conv_id:
        return error_stream(
            title="Parâmetros inválidos",
            message="Use apenas previous_response_id ou conversation_id por requisição.",
            status_code=400,
        )

    file_ids = parse_csv_list(file_ids_qs)
    vector_store_ids = resolve_vector_store_ids(vector_store_ids_qs)
    allowed_tools = parse_csv_list(allowed_tools_qs)
    inferred_policy: Optional[Dict[str, Any]] = None
    web_search_policy_context = str(search_policy_context or ci_policy_context or "").strip() or None
    ci_runtime_policy_context = str(ci_policy_context or search_policy_context or "").strip() or None

    effective_file_search = (
        getattr(settings, "OPENAI_ENABLE_FILE_SEARCH", True)
        if file_search is None
        else file_search
    ) and bool(vector_store_ids)

    user_location = build_user_location(
        city=user_location_city,
        country=user_location_country,
        region=user_location_region,
        timezone=user_location_timezone,
    )

    normalized_search_context_size = str(search_context_size or "").strip().lower() or None

    if normalized_search_context_size and normalized_search_context_size not in SEARCH_CONTEXT_SIZES:
        return error_stream(
            title="Parametro invalido",
            message="search_context_size deve ser um de: low, medium, high.",
            status_code=422,
        )

    web_search_params: Dict[str, Any] = {}
    if normalized_search_context_size:
        web_search_params["search_context_size"] = normalized_search_context_size
    if user_location:
        web_search_params["user_location"] = user_location

    if should_infer_web_search_policy(
        web_search_enabled=web_search,
        allowed_tools=allowed_tools,
        search_context_size=normalized_search_context_size,
        user_text=input,
        context_text=web_search_policy_context,
    ):
        inferred_policy = await infer_web_search_policy(
            client,
            user_text=input,
            context_text=web_search_policy_context,
            model=model,
        )

        if not normalized_search_context_size and inferred_policy.get("search_context_size"):
            web_search_params["search_context_size"] = inferred_policy["search_context_size"]

        allowed_domains = inferred_policy.get("allowed_domains") or []
        if allowed_domains:
            web_search_params["filters"] = {"allowed_domains": allowed_domains}

    file_search_params: Dict[str, Any] = {}
    if file_search_max_num_results is not None:
        file_search_params["max_num_results"] = file_search_max_num_results

    image_ids: List[str] = []
    input_files: List[str] = []
    if file_ids:
        image_ids, input_files, _ = await split_input_files(client, file_ids)

    content_blocks = build_content_blocks(input, image_ids, input_files)
    try:
        ci_runtime = await resolve_code_interpreter_runtime(
            client,
            ci_enabled=ci,
            file_ids=file_ids,
            previous_container_id=ci_container_id,
            explicit_memory_limit=ci_memory_limit,
            user_text=input,
            context_text=ci_runtime_policy_context,
            model=model,
        )
    except HTTPException as exc:
        return error_stream(
            title="Parametro invalido",
            message=str(exc.detail or "Erro ao resolver configuracao do Code Interpreter."),
            status_code=exc.status_code,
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
                        content_blocks=None if is_auto_continue_turn else content_blocks,
                        ci=ci,
                        attachments=None if is_auto_continue_turn else ci_runtime.get("ci_attachments"),
                        ci_container=ci_container_override or ci_runtime.get("ci_container", "auto"),
                        ci_memory_limit=ci_runtime.get("ci_memory_limit"),
                        web_search=web_search,
                        web_search_params=web_search_params or None,
                        file_search=effective_file_search,
                        vector_store_ids=vector_store_ids or None,
                        file_search_params=file_search_params or None,
                        image_generation=image_generation,
                        previous_response_id=turn_previous_id,
                        conversation=turn_conversation_id,
                        model=model,
                        parallel_tool_calls=True,
                        tool_choice="auto",
                        allowed_tools=allowed_tools or None,
                        allowed_tools_mode=allowed_tools_mode,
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
        route_tag="route:stream",
        ready_payload={
            "ok": True,
            "ci": ci,
            "model": model,
            "files": len(file_ids),
            "previous_response_id": previous_id,
            "conversation_id": conv_id,
        },
        service_runner=make_service_runner(),
        initial_conversation_id=conv_id,
    )
