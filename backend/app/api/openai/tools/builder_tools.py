from typing import List, Dict, Any, Optional, Tuple, Union

from . import (
    create_code_interpreter_tool,
    create_file_search_tool,
    create_image_generation_tool,
    create_mcp_tool,
    create_web_search_tool,
)

BUILTIN_TOOL_TYPES = {
    "code_interpreter",
    "file_search",
    "web_search",
    "web_search_preview",
    "web_search_preview_2025_03_11",
    "image_generation",
    "computer_use_preview",
    "mcp",
}


def _resolve_function_name(tool: Dict[str, Any]) -> str:
    if tool.get("type") != "function":
        return ""

    # Compat com shape atual ("flat") e shape legado aninhado.
    return str(
        tool.get("name")
        or tool.get("function", {}).get("name")
        or ""
    ).strip()


def _build_tool_index(tools: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    tool_index: Dict[str, Dict[str, Any]] = {}

    for tool in tools:
        try:
            tool_type = str(tool.get("type") or "").strip()
            if not tool_type:
                continue

            if tool_type == "function":
                fn_name = _resolve_function_name(tool)
                if fn_name:
                    tool_index[fn_name] = {"type": "function", "name": fn_name}
                continue

            if tool_type == "mcp":
                server_label = str(tool.get("server_label") or "").strip()
                if server_label:
                    tool_index[f"mcp:{server_label}"] = {
                        "type": "mcp",
                        "server_label": server_label,
                    }
                continue

            if tool_type in BUILTIN_TOOL_TYPES:
                canonical_type = "web_search" if tool_type.startswith("web_search") else tool_type
                tool_index[canonical_type] = {"type": canonical_type}
        except Exception:
            continue

    return tool_index


def build_tools(
    *,
    # Code Interpreter
    ci: bool = False,
    attachments: Optional[List[str]] = None,
    ci_container: Union[str, Dict[str, Any]] = "auto",
    ci_memory_limit: Optional[str] = None,
    # Web Search
    web_search: bool = False,
    web_search_params: Optional[Dict[str, Any]] = None,
    # File Search
    file_search: bool = False,
    vector_store_ids: Optional[List[str]] = None,
    file_search_params: Optional[Dict[str, Any]] = None,
    # Image Generation
    image_generation: bool = False,
    image_generation_params: Optional[Dict[str, Any]] = None,
    # Remote MCP
    mcp_tools: Optional[List[Dict[str, Any]]] = None,
    # Ferramentas customizadas
    custom_tools: Optional[List[Dict[str, Any]]] = None,
) -> Tuple[List[Dict[str, Any]], Dict[str, Dict[str, Any]]]:
    tools: List[Dict[str, Any]] = []

    if ci:
        tools.append(
            create_code_interpreter_tool(
                file_ids=attachments,
                container=ci_container,
                memory_limit=ci_memory_limit,
            )
        )

    if web_search:
        tools.append(create_web_search_tool(**(web_search_params or {})))

    if file_search and vector_store_ids:
        tools.append(
            create_file_search_tool(
                vector_store_ids=vector_store_ids,
                **(file_search_params or {}),
            )
        )

    if image_generation:
        tools.append(create_image_generation_tool(**(image_generation_params or {})))

    for mcp_tool in mcp_tools or []:
        if not isinstance(mcp_tool, dict):
            continue
        tools.append(create_mcp_tool(**mcp_tool))

    if custom_tools:
        tools.extend(custom_tools)

    return tools, _build_tool_index(tools)
