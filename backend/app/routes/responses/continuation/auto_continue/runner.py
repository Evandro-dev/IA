from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable, Dict, Optional

from app.core.settings import settings

from ...streaming.events import build_completed_response_payload, extract_output_item, serialize_response_event

OnEvent = Callable[[str, Any], Awaitable[None]]
RunTurn = Callable[[OnEvent, Optional[str], int, Optional[str]], Awaitable[None]]

CODE_INTERPRETER_AUTO_CONTINUE_INPUT = (
    "Continue a tarefa usando o resultado da execucao anterior do code_interpreter. "
    "Nao diga que vai fazer depois. Entregue agora o resultado concreto no mesmo idioma do usuario. "
    "Se ainda precisar de mais uma execucao do code_interpreter, faca isso agora e finalize nesta mesma resposta. "
    "Se um arquivo foi gerado, cite-o claramente ou forneca o link/sandbox resultante."
)


def _tool_usage_state() -> Dict[str, bool]:
    return {
        "code_interpreter_used": False,
        "web_search_used": False,
        "file_search_used": False,
    }


@dataclass
class AutoContinueTurnState:
    response_id: Optional[str] = None
    conversation_id: Optional[str] = None
    container_id: Optional[str] = None
    completed_payload: Optional[Dict[str, Any]] = None
    tool_usage: Dict[str, bool] = field(default_factory=_tool_usage_state)

    def observe(self, event: str, data: Any) -> None:
        lifecycle_payload = serialize_response_event(data)
        if isinstance(lifecycle_payload, dict):
            response_id = str(lifecycle_payload.get("response_id") or "").strip()
            conversation_id = str(lifecycle_payload.get("conversation_id") or "").strip()
            if response_id:
                self.response_id = response_id
            if conversation_id:
                self.conversation_id = conversation_id

        if event == "response.completed":
            self.completed_payload = build_completed_response_payload(data)
            for item in (self.completed_payload or {}).get("output_items") or []:
                self._mark_tool_usage_from_item(item)

        if event in {"response.output_item.added", "response.output_item.done"}:
            item = extract_output_item(data)
            if item:
                self._mark_tool_usage_from_item(item)

        if isinstance(data, dict):
            container_id = str(data.get("container_id") or "").strip()
            if container_id:
                self.container_id = container_id

        if event in {"ci.in_progress", "ci.interpreting", "ci.code.delta", "ci.code.done", "ci.completed"}:
            self.tool_usage["code_interpreter_used"] = True

    def _mark_tool_usage_from_item(self, item: Dict[str, Any]) -> None:
        item_type = str(item.get("type") or "").strip().lower()
        if item_type == "web_search_call":
            self.tool_usage["web_search_used"] = True
        elif item_type == "file_search_call":
            self.tool_usage["file_search_used"] = True
        elif "code_interpreter" in item_type:
            self.tool_usage["code_interpreter_used"] = True
            container_id = str(item.get("container_id") or "").strip()
            if container_id:
                self.container_id = container_id


def _last_output_item_type(completed_payload: Optional[Dict[str, Any]]) -> str:
    if not isinstance(completed_payload, dict):
        return ""

    output_items = completed_payload.get("output_items") or []
    for item in reversed(output_items):
        if not isinstance(item, dict):
            continue
        item_type = str(item.get("type") or "").strip().lower()
        if item_type:
            return item_type
    return ""


def should_auto_continue_after_code_interpreter(
    turn_state: AutoContinueTurnState,
    *,
    attempt_index: int,
) -> bool:
    if not getattr(settings, "OPENAI_ENABLE_CODE_INTERPRETER_AUTO_CONTINUE", True):
        return False

    max_attempts = max(
        0,
        int(getattr(settings, "OPENAI_CODE_INTERPRETER_AUTO_CONTINUE_MAX_ATTEMPTS", 1) or 0),
    )
    if attempt_index >= max_attempts:
        return False

    if not turn_state.tool_usage.get("code_interpreter_used"):
        return False

    completed_payload = turn_state.completed_payload or {}
    status = str(completed_payload.get("status") or "").strip().lower()
    if status != "completed":
        return False

    response_id = str(completed_payload.get("response_id") or turn_state.response_id or "").strip()
    if not response_id:
        return False

    last_output_item_type = _last_output_item_type(completed_payload)
    return "code_interpreter" in last_output_item_type


async def run_with_code_interpreter_auto_continue(
    *,
    on_event: OnEvent,
    run_turn: RunTurn,
) -> None:
    auto_continue_attempt = 0
    previous_response_id_override: Optional[str] = None
    ci_container_override: Optional[str] = None

    while True:
        turn_state = AutoContinueTurnState()

        async def tracked_on_event(event: str, data: Any) -> None:
            turn_state.observe(event, data)
            await on_event(event, data)

        await run_turn(
            tracked_on_event,
            previous_response_id_override,
            auto_continue_attempt,
            ci_container_override,
        )

        if not should_auto_continue_after_code_interpreter(
            turn_state,
            attempt_index=auto_continue_attempt,
        ):
            return

        previous_response_id_override = str(
            (turn_state.completed_payload or {}).get("response_id")
            or turn_state.response_id
            or ""
        ).strip() or None
        ci_container_override = str(turn_state.container_id or "").strip() or ci_container_override
        auto_continue_attempt += 1

        if not previous_response_id_override:
            return

        await on_event(
            "auto_continue.reset",
            {
                "attempt": auto_continue_attempt,
                "reason": "terminal_code_interpreter_call",
                "previous_response_id": previous_response_id_override,
                "container_id": ci_container_override,
            },
        )


__all__ = [
    "CODE_INTERPRETER_AUTO_CONTINUE_INPUT",
    "AutoContinueTurnState",
    "run_with_code_interpreter_auto_continue",
    "should_auto_continue_after_code_interpreter",
]
