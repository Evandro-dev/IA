from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from .activity import collect_activity
from .annotations import collect_annotations, dedup_annotations, enrich_annotations_from_stream_text
from .artifacts import (
    collect_generated_artifacts,
    filter_sources_against_generated_artifacts,
)
from .serializers import conversation_id_from_response, response_obj_from_event, to_plain_data
from .sources import collect_sources


def build_metadata_payload(
    *,
    output_items: Sequence[object],
    annotations: Sequence[object] | None = None,
    stream_text: str | None = None,
    reasoning: Any = None,
    response_id: str | None = None,
    conversation_id: str | None = None,
    status: str | None = None,
    model: str | None = None,
) -> dict[str, Any]:
    safe_output_items = [item for item in (output_items or []) if isinstance(item, dict)]
    streamed_annotations = enrich_annotations_from_stream_text(
        [entry for entry in annotations or [] if isinstance(entry, dict)],
        stream_text,
    )
    merged_annotations = dedup_annotations(
        [*collect_annotations(safe_output_items), *streamed_annotations]
    )
    generated_artifacts = collect_generated_artifacts(safe_output_items, merged_annotations)
    sources = filter_sources_against_generated_artifacts(
        collect_sources(safe_output_items, merged_annotations),
        generated_artifacts,
    )
    return {
        "response_id": response_id,
        "conversation_id": conversation_id,
        "status": status,
        "model": model,
        "reasoning": reasoning,
        "output_items": safe_output_items,
        "annotations": merged_annotations,
        "sources": sources,
        "generated_artifacts": generated_artifacts,
        "activity": collect_activity(safe_output_items, reasoning),
    }


def build_completed_response_payload(data: Any) -> dict[str, Any] | None:
    response_obj = response_obj_from_event(data)
    if response_obj is None:
        return None

    response_plain = to_plain_data(response_obj)
    if not isinstance(response_plain, dict):
        return None

    output_items = response_plain.get("output") or []
    if not isinstance(output_items, list):
        output_items = []

    reasoning = response_plain.get("reasoning")
    return build_metadata_payload(
        output_items=output_items,
        annotations=None,
        reasoning=reasoning,
        response_id=response_plain.get("id"),
        conversation_id=conversation_id_from_response(response_obj),
        status=response_plain.get("status"),
        model=response_plain.get("model"),
    )


__all__ = ["build_completed_response_payload", "build_metadata_payload"]
