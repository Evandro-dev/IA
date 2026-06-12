from __future__ import annotations

from dataclasses import asdict
from typing import Any, Dict, List, Literal, Optional

from fastapi import APIRouter, Query
from pydantic import BaseModel, Field

from ..code_interpreter import normalize_code_interpreter_policy
from ..policies import (
    decide_code_interpreter_policy,
    decide_web_search_policy,
    get_embedding_backend_status,
    predict_local_label,
    run_policy_evaluation,
)
from ..policies.modeling.learning import VALID_POLICY_LABELS, record_policy_feedback
from ..web_search import normalize_web_search_policy


router = APIRouter(prefix="/api/ai/policy", tags=["ai-policy"])


class PolicyPreviewBody(BaseModel):
    kind: Literal["web", "ci"] = Field(description="Policy family to evaluate locally.")
    input: Optional[str] = Field(default=None, description="Current user text.")
    context: Optional[str] = Field(default=None, description="Short recent context for policy only.")
    attachment_hints: Optional[List[Dict[str, Any]]] = Field(default=None)
    previous_container_id: Optional[str] = Field(default=None)


class PolicyFeedbackBody(BaseModel):
    kind: Literal["web", "ci"]
    label: str
    input: str


def _prediction_payload(kind: str, text: Optional[str]) -> Dict[str, Any]:
    prediction = predict_local_label(kind=kind, text=text)
    return {
        "label": prediction.label,
        "confidence": prediction.confidence,
        "margin": prediction.margin,
    }


@router.post("/preview")
async def preview_policy(payload: PolicyPreviewBody) -> Dict[str, Any]:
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
        "embedding_backend": asdict(get_embedding_backend_status()),
    }


@router.post("/feedback")
async def add_policy_feedback(payload: PolicyFeedbackBody) -> Dict[str, Any]:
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
async def evaluate_policy(
    kind: Optional[Literal["web", "ci"]] = Query(default=None),
    limit: Optional[int] = Query(default=None, ge=1, le=500),
    include_cases: bool = Query(default=False),
) -> Dict[str, Any]:
    return run_policy_evaluation(
        kind=kind,
        limit=limit,
        include_cases=include_cases,
    )


__all__ = ["router"]
