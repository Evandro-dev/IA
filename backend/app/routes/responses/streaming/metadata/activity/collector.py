from __future__ import annotations

from typing import Any, Dict, List, Optional

from ..serializers import to_plain_data


def extract_reasoning_summary(reasoning: Any) -> Optional[str]:
    plain = to_plain_data(reasoning)

    if isinstance(plain, dict):
        summary = plain.get("summary")
    else:
        summary = plain

    if isinstance(summary, str):
        text = " ".join(summary.split())
        return text or None

    if isinstance(summary, list):
        parts = []
        for item in summary:
            if isinstance(item, dict):
                text = str(item.get("text") or item.get("summary") or "").strip()
            else:
                text = str(item or "").strip()
            if text:
                parts.append(text)
        joined = " ".join(parts).strip()
        return joined or None

    return None


def collect_activity(output_items: List[Dict[str, Any]], reasoning: Any) -> List[Dict[str, Any]]:
    activity: List[Dict[str, Any]] = []

    reasoning_summary = extract_reasoning_summary(reasoning)
    if reasoning_summary:
        activity.append(
            {
                "id": "reasoning",
                "type": "reasoning",
                "title": "Pensando",
                "status": "completed",
                "summary": reasoning_summary,
                "details": [],
            }
    )

    for item in output_items:
        if not isinstance(item, dict):
            continue
        item_type = str(item.get("type") or "").strip()
        item_id = str(item.get("id") or item_type or len(activity)).strip()
        status = str(item.get("status") or "").strip() or None

        if item_type == "web_search_call":
            action = item.get("action") or {}
            if not isinstance(action, dict):
                action = {}
            queries = []
            raw_queries = action.get("queries") or []
            if not isinstance(raw_queries, list):
                raw_queries = [raw_queries]
            for entry in raw_queries:
                if isinstance(entry, dict):
                    query_text = str(entry.get("query") or "").strip()
                else:
                    query_text = str(entry or "").strip()
                if query_text:
                    queries.append(query_text)

            details = []
            if queries:
                details.append(f"{len(queries)} consulta(s)")
            source_count = len(action.get("sources") or [])
            if source_count:
                details.append(f"{source_count} fonte(s)")

            activity.append(
                {
                    "id": item_id,
                    "type": "web_search",
                    "title": "Web search",
                    "status": status,
                    "details": details,
                    "queries": queries,
                }
            )
            continue

        if item_type == "file_search_call":
            results = item.get("results") or []
            if not isinstance(results, list):
                results = []
            details = [f"{len(results)} resultado(s)"] if results else []
            activity.append(
                {
                    "id": item_id,
                    "type": "file_search",
                    "title": "File search",
                    "status": status,
                    "details": details,
                }
            )
            continue

        if "code_interpreter" in item_type:
            details = []
            container_id = str(item.get("container_id") or "").strip()
            if container_id:
                details.append(container_id)
            activity.append(
                {
                    "id": item_id,
                    "type": "code_interpreter",
                    "title": "Code interpreter",
                    "status": status,
                    "details": details,
                }
            )
            continue

        if item_type == "function_call":
            fn_name = str(item.get("name") or "").strip() or "function"
            activity.append(
                {
                    "id": item_id,
                    "type": "function_call",
                    "title": fn_name,
                    "status": status,
                    "details": [],
                }
            )

    return activity


__all__ = ["collect_activity", "extract_reasoning_summary"]
