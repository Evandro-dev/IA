from __future__ import annotations

from typing import Optional, Dict, Any, List
from urllib.parse import urlparse

# Possíveis valores para search_context_size (documentação OpenAI)
SEARCH_CONTEXT_SIZES = {"low", "medium", "high"}


def _normalize_allowed_domains(values: Any) -> List[str]:
    if not isinstance(values, list):
        return []

    seen = set()
    domains: List[str] = []
    for raw in values:
        value = str(raw or "").strip().lower()
        if not value:
            continue
        parsed = urlparse(value if "://" in value else f"https://{value}")
        host = (parsed.netloc or parsed.path.split("/")[0]).strip().lower().strip(".")
        if host.startswith("www."):
            host = host[4:]
        if not host or host in seen:
            continue
        seen.add(host)
        domains.append(host)
    return domains

def create_web_search_tool(
    user_location: Optional[Dict[str, Any]] = None,
    search_context_size: Optional[str] = None,
    filters: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Cria a definição da ferramenta 'web_search' para a Responses API.

    Args:
        user_location: Dicionário com {type: "approximate", city?, country?, region?, timezone?}
        search_context_size: "low", "medium" ou "high" (controla quantidade de resultados).

    Returns:
        Dicionário no formato da OpenAI: {"type": "web_search", ...}
    """
    tool: Dict[str, Any] = {"type": "web_search"}

    if user_location:
        tool["user_location"] = user_location

    normalized_search_context_size = str(search_context_size or "").strip().lower()
    if normalized_search_context_size:
        if normalized_search_context_size not in SEARCH_CONTEXT_SIZES:
            raise ValueError(f"search_context_size deve ser um de {SEARCH_CONTEXT_SIZES}")
        tool["search_context_size"] = normalized_search_context_size

    if filters:
        allowed_domains = _normalize_allowed_domains(filters.get("allowed_domains"))
        if allowed_domains:
            tool["filters"] = {"allowed_domains": allowed_domains}

    return tool
