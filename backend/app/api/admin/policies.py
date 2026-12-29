from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, Query

from app.schemas.admin.policies import PolicyFeedbackBody, PolicyPreviewBody
from app.services.admin import policies

router = APIRouter(prefix="/admin/policies", tags=["ai-policy"])


@router.post("/preview")
def preview_policy(payload: PolicyPreviewBody) -> dict[str, Any]:
    return policies.preview_policy(payload)


@router.post("/feedback")
def add_policy_feedback(payload: PolicyFeedbackBody) -> dict[str, Any]:
    return policies.add_policy_feedback(payload)


@router.get("/eval")
def evaluate_policy(
    kind: Literal["web", "ci"] | None = Query(default=None),
    limit: int | None = Query(default=None, ge=1, le=500),
    include_cases: bool = Query(default=False),
) -> dict[str, Any]:
    return policies.evaluate_policy(
        kind=kind,
        limit=limit,
        include_cases=include_cases,
    )


__all__ = ["router"]
