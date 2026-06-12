from __future__ import annotations

from importlib import import_module
from typing import Any

from .core import (
    Settings,
    __version__,
    get_settings,
    register_exception_handlers,
    settings,
    setup_cors,
    setup_docs,
    tags_metadata,
)
from .utils import (
    next_event_id,
    parse_last_event_id,
    short_id,
    stable_id,
    time_ordered_id,
)

_LAZY_EXPORTS = {
    "Conversation": ("app.models", "Conversation"),
    "MemoryItem": ("app.models", "MemoryItem"),
    "Message": ("app.models", "Message"),
    "api_router": ("app.routes", "api_router"),
    "app": ("app.main", "app"),
    "containers_router": ("app.routes", "containers_router"),
    "devtools_router": ("app.routes", "devtools_router"),
    "fastapi_app": ("app.main", "app"),
    "format_sse": ("app.infra", "format_sse"),
    "get_app_settings": ("app.api", "get_app_settings"),
    "get_openai_client": ("app.api", "get_openai_client"),
    "monitoring_router": ("app.routes", "monitoring_router"),
    "mount_frontend": ("app.routes", "mount_frontend"),
    "responses_router": ("app.routes", "responses_router"),
    "sse_response": ("app.infra", "sse_response"),
    "telemetry_router": ("app.routes", "telemetry_router"),
}


def __getattr__(name: str) -> Any:
    target = _LAZY_EXPORTS.get(name)
    if target:
        module_name, attr_name = target
        value = getattr(import_module(module_name), attr_name)
        globals()[name] = value
        return value
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    "Conversation",
    "MemoryItem",
    "Message",
    "Settings",
    "__version__",
    "api_router",
    "app",
    "containers_router",
    "devtools_router",
    "fastapi_app",
    "format_sse",
    "get_app_settings",
    "get_openai_client",
    "get_settings",
    "monitoring_router",
    "mount_frontend",
    "next_event_id",
    "parse_last_event_id",
    "register_exception_handlers",
    "responses_router",
    "settings",
    "setup_cors",
    "setup_docs",
    "short_id",
    "sse_response",
    "stable_id",
    "tags_metadata",
    "telemetry_router",
    "time_ordered_id",
]
