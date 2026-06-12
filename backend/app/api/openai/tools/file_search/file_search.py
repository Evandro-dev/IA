from typing import List, Optional, Dict, Any

def create_file_search_tool(
    vector_store_ids: List[str],
    max_num_results: Optional[int] = None,
    ranking_options: Optional[Dict[str, Any]] = None,
    filters: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Cria a definição da ferramenta 'file_search' para a Responses API.

    Args:
        vector_store_ids: Lista de IDs dos vector stores a serem pesquisados.
        max_num_results: Limite máximo de resultados (padrão da OpenAI: 10).
        ranking_options: Configurações avançadas de ranking.
        filters: Filtros opcionais sobre atributos indexados.

    Returns:
        Dicionário no formato da OpenAI: {"type": "file_search", "vector_store_ids": [...]}
    """
    if not vector_store_ids:
        raise ValueError("É necessário fornecer pelo menos um vector_store_id")

    tool: Dict[str, Any] = {
        "type": "file_search",
        "vector_store_ids": list(dict.fromkeys(vector_store_ids))  # dedup
    }

    if max_num_results is not None:
        if max_num_results < 1 or max_num_results > 50:
            raise ValueError("max_num_results deve estar entre 1 e 50")
        tool["max_num_results"] = max_num_results

    if ranking_options:
        tool["ranking_options"] = ranking_options

    if filters:
        tool["filters"] = filters

    return tool
