from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Any, Awaitable, Callable, Dict, Optional

OnEvent = Callable[[str, Any], Awaitable[None]]
InvokeTurn = Callable[[Optional[str], Optional[str]], Awaitable[None]]


@dataclass(frozen=True)
class ContinuationRecoveryDecision:
    code: str
    param: str
    message: str
    clear_previous_response_id: bool = False
    clear_conversation_id: bool = False


def _extract_error_dict(exc: Exception) -> Dict[str, Any]:
    body = getattr(exc, "body", None)
    if isinstance(body, dict):
        error = body.get("error")
        if isinstance(error, dict):
            return dict(error)

    message = str(exc or "")
    match = re.search(r"\{'error':\s*(\{.*\})\s*\}$", message)
    if not match:
        return {}

    raw_error = match.group(1)

    code_match = re.search(r"'code':\s*'([^']+)'", raw_error)
    param_match = re.search(r"'param':\s*'([^']+)'", raw_error)
    message_match = re.search(r"'message':\s*\"([^\"]+)\"", raw_error)
    if not message_match:
        message_match = re.search(r"'message':\s*'([^']+)'", raw_error)

    parsed: Dict[str, Any] = {}
    if code_match:
        parsed["code"] = code_match.group(1)
    if param_match:
        parsed["param"] = param_match.group(1)
    if message_match:
        parsed["message"] = message_match.group(1)
    return parsed


def classify_continuation_recovery_error(
    exc: Exception,
) -> Optional[ContinuationRecoveryDecision]:
    error = _extract_error_dict(exc)

    code = str(error.get("code") or "").strip().lower()
    param = str(error.get("param") or "").strip().lower()
    message = str(error.get("message") or exc).strip()
    message_lower = message.lower()

    if code == "previous_response_not_found" or (
        param == "previous_response_id"
        and ("not found" in message_lower or "nao encontrado" in message_lower)
    ):
        return ContinuationRecoveryDecision(
            code=code or "previous_response_not_found",
            param=param or "previous_response_id",
            message=message,
            clear_previous_response_id=True,
        )

    if code == "conversation_not_found" or (
        param in {"conversation", "conversation_id"}
        and ("not found" in message_lower or "nao encontrado" in message_lower)
    ):
        return ContinuationRecoveryDecision(
            code=code or "conversation_not_found",
            param=param or "conversation",
            message=message,
            clear_conversation_id=True,
        )

    return None


async def run_turn_with_continuation_recovery(
    *,
    on_event: OnEvent,
    invoke_turn: InvokeTurn,
    previous_response_id: Optional[str],
    conversation_id: Optional[str],
    allow_recovery: bool,
    recovery_state: Dict[str, bool],
) -> None:
    try:
        await invoke_turn(previous_response_id, conversation_id)
        return
    except Exception as exc:
        decision = classify_continuation_recovery_error(exc)
        should_retry_fresh = bool(
            allow_recovery
            and decision
            and not recovery_state.get("did_retry_fresh")
            and (
                (decision.clear_previous_response_id and previous_response_id)
                or (decision.clear_conversation_id and conversation_id)
            )
        )
        if not should_retry_fresh:
            raise

        recovery_state["did_retry_fresh"] = True
        await on_event(
            "continuation.recovered",
            {
                "reason": decision.code,
                "param": decision.param,
                "message": decision.message,
                "cleared_previous_response_id": bool(decision.clear_previous_response_id),
                "cleared_conversation_id": bool(decision.clear_conversation_id),
            },
        )
        await invoke_turn(
            None if decision.clear_previous_response_id else previous_response_id,
            None if decision.clear_conversation_id else conversation_id,
        )


__all__ = [
    "ContinuationRecoveryDecision",
    "classify_continuation_recovery_error",
    "run_turn_with_continuation_recovery",
]
