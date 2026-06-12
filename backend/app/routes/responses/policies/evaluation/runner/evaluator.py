from __future__ import annotations

from dataclasses import asdict
from typing import Any, Dict, Iterable, List, Optional

from ...code_interpreter import decide_code_interpreter_policy
from ...modeling.local_model import get_embedding_backend_status, predict_local_label
from ...web_search import decide_web_search_policy
from ..cases import EVAL_CASES, PolicyEvalCase, expected_fields


def _decide_case(case: PolicyEvalCase) -> Dict[str, Any]:
    if case.kind == "web":
        return decide_web_search_policy(user_text=case.text, context_text=case.context)
    if case.kind == "ci":
        return decide_code_interpreter_policy(
            user_text=case.text,
            context_text=case.context,
            attachment_hints=list(case.attachment_hints),
            previous_container_id=case.previous_container_id,
        )
    return {}


def _matches_expected(
    decision: Dict[str, Any],
    expected: Dict[str, Any],
) -> Dict[str, Dict[str, Any]]:
    mismatches: Dict[str, Dict[str, Any]] = {}
    for key, expected_value in expected.items():
        actual_value = decision.get(key)
        if actual_value != expected_value:
            mismatches[key] = {"expected": expected_value, "actual": actual_value}
    return mismatches


def _case_to_dict(case: PolicyEvalCase, decision: Dict[str, Any]) -> Dict[str, Any]:
    expected = dict(case.expected)
    mismatches = _matches_expected(decision, expected)
    prediction = predict_local_label(kind=case.kind, text=case.text)
    return {
        "case_id": case.case_id,
        "kind": case.kind,
        "text": case.text,
        "expected": expected,
        "passed": not mismatches,
        "mismatches": mismatches,
        "decision": decision,
        "local_prediction": {
            "label": prediction.label,
            "confidence": prediction.confidence,
            "margin": prediction.margin,
        },
    }


def _select_cases(kind: Optional[str], limit: Optional[int]) -> Iterable[PolicyEvalCase]:
    normalized_kind = str(kind or "").strip().lower()
    selected = [case for case in EVAL_CASES if not normalized_kind or case.kind == normalized_kind]
    if limit is not None:
        selected = selected[: max(0, int(limit))]
    return selected


def run_policy_evaluation(
    *,
    kind: Optional[str] = None,
    limit: Optional[int] = None,
    include_cases: bool = True,
) -> Dict[str, Any]:
    results: List[Dict[str, Any]] = []
    by_kind: Dict[str, Dict[str, Any]] = {}

    for case in _select_cases(kind, limit):
        decision = _decide_case(case)
        result = _case_to_dict(case, decision)
        results.append(result)

        bucket = by_kind.setdefault(case.kind, {"total": 0, "passed": 0, "accuracy": 0.0})
        bucket["total"] += 1
        if result["passed"]:
            bucket["passed"] += 1

    for bucket in by_kind.values():
        total = int(bucket["total"])
        bucket["accuracy"] = round(float(bucket["passed"]) / total, 4) if total else 0.0

    total = len(results)
    passed = sum(1 for result in results if result["passed"])
    response = {
        "total": total,
        "passed": passed,
        "failed": total - passed,
        "accuracy": round(float(passed) / total, 4) if total else 0.0,
        "by_kind": by_kind,
        "embedding_backend": asdict(get_embedding_backend_status()),
    }
    if include_cases:
        response["cases"] = results
    return response


__all__ = [
    "EVAL_CASES",
    "PolicyEvalCase",
    "expected_fields",
    "run_policy_evaluation",
]
