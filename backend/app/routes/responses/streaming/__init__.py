from .events import (
    build_completed_response_payload,
    build_metadata_payload,
    conversation_id_from_response,
    extract_annotation,
    extract_output_item,
    serialize_response_event,
    to_plain_data,
)
from .bridge import (
    OnEvent,
    ServiceRunner,
    create_sse_streaming_response,
    error_stream,
)
from .telemetry import TELEMETRY


def __getattr__(name: str):
    if name == "router":
        from .route import router

        return router
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    "OnEvent",
    "ServiceRunner",
    "TELEMETRY",
    "build_completed_response_payload",
    "build_metadata_payload",
    "conversation_id_from_response",
    "create_sse_streaming_response",
    "error_stream",
    "extract_annotation",
    "extract_output_item",
    "router",
    "serialize_response_event",
    "to_plain_data",
]
