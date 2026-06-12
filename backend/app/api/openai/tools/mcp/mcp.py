from typing import Optional, Dict, Any, List


def create_mcp_tool(
    *,
    server_label: str,
    server_url: Optional[str] = None,
    connector_id: Optional[str] = None,
    authorization: Optional[str] = None,
    require_approval: Optional[str] = None,
    allowed_tools: Optional[List[str]] = None,
    headers: Optional[Dict[str, str]] = None,
    extra: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    if not str(server_label or "").strip():
        raise ValueError("server_label é obrigatório para tools MCP.")

    if not server_url and not connector_id:
        raise ValueError("Forneça server_url ou connector_id para tools MCP.")

    tool: Dict[str, Any] = {
        "type": "mcp",
        "server_label": str(server_label).strip(),
    }

    if server_url:
        tool["server_url"] = str(server_url).strip()

    if connector_id:
        tool["connector_id"] = str(connector_id).strip()

    if authorization:
        tool["authorization"] = authorization

    if require_approval:
        tool["require_approval"] = require_approval

    if allowed_tools:
        tool["allowed_tools"] = [name for name in dict.fromkeys(allowed_tools) if str(name).strip()]

    if headers:
        tool["headers"] = dict(headers)

    if extra:
        tool.update(dict(extra))

    return tool
