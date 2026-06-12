from typing import List, Optional, Dict, Any, Union

def create_code_interpreter_tool(
    file_ids: Optional[List[str]] = None,
    container: Union[str, Dict[str, Any]] = "auto",
    memory_limit: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Cria a definição da ferramenta 'code_interpreter' para a Responses API.

    - container pode ser:
      * "auto" (padrão)  -> {"type":"auto"}
      * dict             -> {"type":"auto", ...}
      * string cntr_...  -> (container explícito; normalmente sem file_ids aqui)

    Args:
        file_ids: IDs de arquivos para anexar no modo container auto (via container.file_ids).
        container: "auto", dict, ou um container_id (cntr_...).
        memory_limit: opcional (ex.: "4g", "16g") — aplicado só quando container é dict/auto.
    """
    # 1) container explícito (string != "auto")
    if isinstance(container, str) and container != "auto":
        if file_ids:
            # Se você estiver usando container explícito, o normal é adicionar arquivos via Containers Files API
            raise ValueError("Não use file_ids junto com container explícito. Use Containers Files API.")
        return {"type": "code_interpreter", "container": container}

    # 2) container auto (dict)
    container_obj: Dict[str, Any]
    if isinstance(container, dict):
        container_obj = dict(container)
    else:
        container_obj = {"type": "auto"}

    if memory_limit:
        container_obj["memory_limit"] = memory_limit

    tool: Dict[str, Any] = {"type": "code_interpreter", "container": container_obj}

    if file_ids:
        unique_ids = list(dict.fromkeys(file_ids))
        tool["container"]["file_ids"] = unique_ids

    return tool