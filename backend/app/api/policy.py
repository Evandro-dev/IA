from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, Query
from pydantic import BaseModel, ConfigDict, Field

from app.policies.ci import normalize_code_interpreter_policy
from app.policies.search import normalize_web_search_policy

from ..policies import (
    decide_code_interpreter_policy,
    decide_web_search_policy,
    get_embedding_backend_status,
    predict_local_label,
    run_policy_evaluation,
)
from ..policies.modeling.learning import VALID_POLICY_LABELS, record_policy_feedback

router = APIRouter(prefix="/admin/policies", tags=["ai-policy"])


class PolicyPreviewBody(BaseModel):
    model_config = ConfigDict(str_max_length=4000, extra="forbid")
    kind: Literal["web", "ci"] = Field(description="Policy family to evaluate locally.")
    input: str | None = Field(default=None, description="Current user text.")
    context: str | None = Field(default=None, description="Short recent context for policy only.")
    attachment_hints: list[dict[str, Any]] | None = Field(default=None)
    previous_container_id: str | None = Field(default=None)


class PolicyFeedbackBody(BaseModel):
    model_config = ConfigDict(str_max_length=4000, extra="forbid")
    kind: Literal["web", "ci"]
    label: str
    input: str


def _prediction_payload(kind: str, text: str | None) -> dict[str, Any]:
    prediction = predict_local_label(kind=kind, text=text)
    return {
        "label": prediction.label,
        "confidence": prediction.confidence,
        "margin": prediction.margin,
    }


@router.post("/preview")
def preview_policy(payload: PolicyPreviewBody) -> dict[str, Any]:
    if payload.kind == "web":
        raw_policy = decide_web_search_policy(
            user_text=payload.input,
            context_text=payload.context,
        )
        policy = normalize_web_search_policy(raw_policy)
    else:
        raw_policy = decide_code_interpreter_policy(
            user_text=payload.input,
            context_text=payload.context,
            attachment_hints=payload.attachment_hints,
            previous_container_id=payload.previous_container_id,
        )
        policy = normalize_code_interpreter_policy(raw_policy)

    return {
        "kind": payload.kind,
        "policy": policy,
        "raw_policy": raw_policy,
        "local_prediction": _prediction_payload(payload.kind, payload.input),
        "embedding_backend": {"active_backend": get_embedding_backend_status().active_backend},
    }


@router.post("/feedback")
def add_policy_feedback(payload: PolicyFeedbackBody) -> dict[str, Any]:
    accepted = record_policy_feedback(
        kind=payload.kind,
        label=payload.label,
        text=payload.input,
    )
    return {
        "ok": accepted,
        "accepted": accepted,
        "kind": payload.kind,
        "label": payload.label,
        "valid_labels": sorted(VALID_POLICY_LABELS.get(payload.kind, set())),
    }


@router.get("/eval")
def evaluate_policy(
    kind: Literal["web", "ci"] | None = Query(default=None),
    limit: int | None = Query(default=None, ge=1, le=500),
    include_cases: bool = Query(default=False),
) -> dict[str, Any]:
    return run_policy_evaluation(
        kind=kind,
        limit=limit,
        include_cases=include_cases,
    )


__all__ = ["router"]
