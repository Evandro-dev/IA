from __future__ import annotations

from typing import Any, Dict, Optional, Sequence

from ..attachments import attachment_profile
from ..prototypes import (
    CI_CONTINUATION_PROTOTYPE,
    CI_INTENT_PROTOTYPES,
    CI_WORKLOAD_PROTOTYPES,
)
from ..terms import (
    CI_CONTINUATION_GROUP,
    CI_EXECUTION_ACTION_GROUP,
    CI_HEAVY_GROUP,
    CI_INTENT_GROUP,
    CI_MEDIUM_GROUP,
    CI_NO_EXECUTION_GROUP,
    CI_RESET_GROUP,
    CI_VERY_HEAVY_GROUP,
    CI_WORKLOAD_GROUPS,
    HEAVY_FILE_EXTS,
    MEDIUM_FILE_EXTS,
)
from ...modeling.local_model import predict_local_label
from ...shared.semantic import collect_prototype_signals
from ...shared.text import collect_group_signals, make_text_profile, normalize_text, reason, score
from ...shared.types import PolicySignal, TermGroup


def has_code_interpreter_intent(*values: Optional[str]) -> bool:
    text = "\n".join(normalize_text(value) for value in values if normalize_text(value))
    profile = make_text_profile(text, None)
    local_prediction = predict_local_label(kind="ci", text=text)
    return bool(
        collect_group_signals(profile, (CI_INTENT_GROUP,))
        or collect_prototype_signals(profile, CI_INTENT_PROTOTYPES)
        or (
            local_prediction.confidence >= 0.24
            and local_prediction.label not in {"", "ci_none"}
        )
    )


def _has_group(user_text: Optional[str], context_text: Optional[str], group: TermGroup) -> bool:
    profile = make_text_profile(user_text, context_text)
    return bool(collect_group_signals(profile, (group,)))


def _append_local_model_signal(signals: list[PolicySignal], profile_current: str):
    prediction = predict_local_label(kind="ci", text=profile_current)
    if prediction.confidence < 0.22:
        return prediction

    details = (f"{prediction.confidence:.2f}", f"m={prediction.margin:.2f}")
    if prediction.label == "ci_medium":
        signals.append(
            PolicySignal(
                "local_model_ci_medium",
                round(1.4 * prediction.confidence, 2),
                details,
            )
        )
    elif prediction.label == "ci_heavy":
        signals.append(
            PolicySignal(
                "local_model_ci_heavy",
                round(4.0 * prediction.confidence, 2),
                details,
            )
        )
    elif prediction.label == "ci_very_heavy":
        signals.append(
            PolicySignal(
                "local_model_ci_very_heavy",
                round(5.0 * prediction.confidence, 2),
                details,
            )
        )
    return prediction


def _append_attachment_signals(signals: list[PolicySignal], attachments, extension_set: set[str]) -> None:
    if attachments.count:
        signals.append(PolicySignal("attachments", min(2.0, 0.7 + attachments.count * 0.25)))
    if extension_set & MEDIUM_FILE_EXTS:
        signals.append(
            PolicySignal(
                "medium_file_types",
                0.9,
                tuple(sorted(extension_set & MEDIUM_FILE_EXTS)),
            )
        )
    if extension_set & HEAVY_FILE_EXTS:
        signals.append(
            PolicySignal(
                "heavy_file_types",
                2.1,
                tuple(sorted(extension_set & HEAVY_FILE_EXTS)),
            )
        )
    if attachments.max_bytes >= 3 * 1024**3 or attachments.total_bytes >= 5 * 1024**3:
        signals.append(PolicySignal("very_large_files", 3.5))
    elif attachments.max_bytes >= 512 * 1024**2 or attachments.total_bytes >= 1024**3:
        signals.append(PolicySignal("large_files", 2.2))


def _direct_code_execution(current_folded: str) -> bool:
    return any(
        term in current_folded
        for term in (
            "corrija e rode",
            "debug",
            "depurar",
            "execute code",
            "rode codigo",
            "rode o codigo",
            "run code",
            "run this code",
        )
    )


def _choose_memory_limit(
    *,
    user_text: Optional[str],
    context_text: Optional[str],
    attachments,
    extension_set: set[str],
    score_value: float,
    local_prediction: Any,
    current_folded: str,
) -> str:
    has_very_large_files = attachments.max_bytes >= 3 * 1024**3 or attachments.total_bytes >= 5 * 1024**3
    has_large_files = attachments.max_bytes >= 512 * 1024**2 or attachments.total_bytes >= 1024**3
    has_heavy_terms = _has_group(user_text, context_text, CI_HEAVY_GROUP)
    has_very_heavy_terms = _has_group(user_text, context_text, CI_VERY_HEAVY_GROUP)
    has_execution_action = _has_group(user_text, context_text, CI_EXECUTION_ACTION_GROUP)
    has_heavy_extensions = bool(extension_set & HEAVY_FILE_EXTS)
    wants_no_execution = bool(
        _has_group(user_text, context_text, CI_NO_EXECUTION_GROUP)
        or (
            local_prediction.confidence >= 0.45
            and local_prediction.label == "ci_none"
        )
    )
    local_very_heavy_prediction = (
        local_prediction.confidence >= 0.5
        and local_prediction.label == "ci_very_heavy"
    )
    local_heavy_prediction = (
        local_prediction.confidence >= 0.45
        and local_prediction.margin >= 0.05
        and local_prediction.label in {"ci_heavy", "ci_very_heavy"}
    )
    has_explicit_heavy_evidence = bool(
        has_heavy_terms
        or has_heavy_extensions
        or has_large_files
        or local_heavy_prediction
    )

    if (
        wants_no_execution
        and not attachments.count
        and not _direct_code_execution(current_folded)
        and (not has_execution_action or local_prediction.label == "ci_none")
        and not has_heavy_terms
        and not has_very_heavy_terms
    ):
        return "1g"
    if has_very_heavy_terms or has_very_large_files or local_very_heavy_prediction:
        return "64g"
    if has_explicit_heavy_evidence or (not attachments.count and score_value >= 4.0):
        return "16g"
    if (
        attachments.count
        or _has_group(user_text, context_text, CI_MEDIUM_GROUP)
        or (
            local_prediction.confidence >= 0.45
            and local_prediction.label == "ci_medium"
        )
        or score_value >= 1.0
    ):
        return "4g"
    return "1g"


def _wants_container_reuse(
    *,
    user_text: Optional[str],
    context_text: Optional[str],
    previous_container_id: Optional[str],
    local_prediction: Any,
) -> bool:
    has_previous_container = bool(str(previous_container_id or "").strip())
    continuation_profile = make_text_profile(user_text, context_text)
    wants_continuation = bool(
        _has_group(user_text, context_text, CI_CONTINUATION_GROUP)
        or collect_prototype_signals(continuation_profile, (CI_CONTINUATION_PROTOTYPE,))
        or (
            local_prediction.confidence >= 0.22
            and local_prediction.label == "ci_continue"
        )
    )
    wants_reset = bool(
        _has_group(user_text, context_text, CI_RESET_GROUP)
        or (
            local_prediction.confidence >= 0.28
            and local_prediction.margin >= 0.05
            and local_prediction.label == "ci_reset"
        )
    )
    return has_previous_container and wants_continuation and not wants_reset


def decide_code_interpreter_policy(
    *,
    user_text: Optional[str] = None,
    context_text: Optional[str] = None,
    attachment_hints: Optional[Sequence[Dict[str, Any]]] = None,
    previous_container_id: Optional[str] = None,
) -> Dict[str, Any]:
    profile = make_text_profile(user_text, context_text)
    attachments = attachment_profile(attachment_hints)
    extension_set = set(attachments.extensions)
    signals = collect_group_signals(profile, CI_WORKLOAD_GROUPS)
    signals.extend(collect_prototype_signals(profile, CI_WORKLOAD_PROTOTYPES))

    local_prediction = _append_local_model_signal(signals, profile.current)
    _append_attachment_signals(signals, attachments, extension_set)

    score_value = score(signals)
    memory_limit = _choose_memory_limit(
        user_text=user_text,
        context_text=context_text,
        attachments=attachments,
        extension_set=extension_set,
        score_value=score_value,
        local_prediction=local_prediction,
        current_folded=profile.current_folded,
    )

    reuse_container = _wants_container_reuse(
        user_text=user_text,
        context_text=context_text,
        previous_container_id=previous_container_id,
        local_prediction=local_prediction,
    )
    if reuse_container:
        signals.append(PolicySignal("reuse_previous_container", 1.0))

    final_score = score(signals)
    confidence_floor = 0.82 if reuse_container else 0.58
    confidence = min(0.95, max(confidence_floor, 0.64 + abs(final_score) * 0.05))
    return {
        "container_mode": "explicit" if reuse_container else "auto",
        "reuse_container": reuse_container,
        "memory_limit": memory_limit,
        "confidence": round(confidence, 2),
        "reason": reason(signals, score_value=final_score),
    }


__all__ = [
    "decide_code_interpreter_policy",
    "has_code_interpreter_intent",
]
