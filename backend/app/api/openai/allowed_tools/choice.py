from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional, Union

BUILTIN_ALLOWED_TOOL_TYPES = {
    "code_interpreter",
    "file_search",
    "web_search",
    "image_generation",
    "computer_use_preview",
}
ALLOWED_TOOLS_MODES = {"auto", "required"}


def normalize_allowed_tools_mode(mode: str) -> str:
    normalized = str(mode or "").strip().lower()
    return normalized if normalized in ALLOWED_TOOLS_MODES else "auto"


def normalize_allowed_tool(
    entry: Union[str, Dict[str, Any]],
    tool_index: Dict[str, Dict[str, Any]],
) -> Optional[Dict[str, Any]]:
    if isinstance(entry, dict):
        return dict(entry)

    raw = str(entry or "").strip()
    if not raw:
        return None

    raw_lower = raw.lower()
    canonical_raw = "web_search" if raw_lower.startswith("web_search") else raw_lower

    indexed = tool_index.get(canonical_raw) or tool_index.get(raw) or tool_index.get(raw_lower)
    if indexed:
        return dict(indexed)

    if raw_lower.startswith("mcp:"):
        tail = raw[4:]
        server_label, _, tool_name = tail.partition(":")
        server_label = server_label.strip()
        tool_name = tool_name.strip()
        if server_label and tool_name:
            return {"type": "mcp", "server_label": server_label, "name": tool_name}
        if server_label:
            return {"type": "mcp", "server_label": server_label}

    for sep in ("/", ":"):
        server_label, found, tool_name = raw.partition(sep)
        if found and server_label.strip() and tool_name.strip():
            return {
                "type": "mcp",
                "server_label": server_label.strip(),
                "name": tool_name.strip(),
            }

    if canonical_raw in BUILTIN_ALLOWED_TOOL_TYPES:
        return None

    return {"type": "function", "name": raw}


def build_allowed_tools_choice(
    *,
    allowed_tools: Optional[Iterable[Union[str, Dict[str, Any]]]],
    tool_index: Dict[str, Dict[str, Any]],
    mode: str,
) -> Optional[Dict[str, Any]]:
    normalized_allowed_tools: List[Dict[str, Any]] = [
        spec
        for spec in (
            normalize_allowed_tool(entry, tool_index)
            for entry in (allowed_tools or [])
        )
        if spec
    ]
    if not normalized_allowed_tools:
        return None

    return {
        "type": "allowed_tools",
        "mode": normalize_allowed_tools_mode(mode),
        "tools": normalized_allowed_tools,
    }


__all__ = [
    "BUILTIN_ALLOWED_TOOL_TYPES",
    "ALLOWED_TOOLS_MODES",
    "build_allowed_tools_choice",
    "normalize_allowed_tool",
    "normalize_allowed_tools_mode",
]
