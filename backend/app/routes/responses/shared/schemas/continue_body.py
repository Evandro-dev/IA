from __future__ import annotations

from typing import Dict, List, Optional, Union

from pydantic import BaseModel, Field


class ContinueBody(BaseModel):
    previous_response_id: Optional[str] = Field(default=None, description="ID da response anterior")
    conversation_id: Optional[str] = Field(default=None, description="ID de uma conversation persistente da OpenAI")
    input: Optional[List[Dict[str, object]]] = Field(default=None, description="Blocks incrementais do usuário")
    instructions: Optional[Union[str, List[str]]] = Field(
        default=None,
        description="Instruções adicionais (string ou lista)",
    )
    model: Optional[str] = Field(default=None, description="Modelo para a continuação")
    ci: bool = Field(default=True, description="Habilitar Code Interpreter")
    ci_container_id: Optional[str] = Field(
        default=None,
        description="Container anterior do Code Interpreter para possivel reuso explicito",
    )
    ci_memory_limit: Optional[str] = Field(
        default=None,
        description="Override opcional do memory_limit do Code Interpreter",
    )
    ci_policy_context: Optional[str] = Field(
        default=None,
        description="Resumo curto das ultimas mensagens para inferencia automatica da policy do Code Interpreter",
    )
    web_search: Optional[bool] = Field(default=None, description="Habilitar web search")
    search_context_size: Optional[str] = Field(default=None, description="Contexto do web search")
    search_policy_context: Optional[str] = Field(
        default=None,
        description="Resumo curto das ultimas mensagens para inferencia automatica da policy de web search",
    )
    user_location: Optional[Dict[str, object]] = Field(
        default=None,
        description="Localização aproximada para web search",
    )
    file_search: Optional[bool] = Field(default=None, description="Habilitar file search")
    vector_store_ids: Optional[List[str]] = Field(default=None, description="Vector stores para file search")
    file_search_max_num_results: Optional[int] = Field(
        default=None,
        description="Limite de resultados do file search",
    )
    image_generation: Optional[bool] = Field(default=None, description="Habilitar image generation")
    image_generation_params: Optional[Dict[str, object]] = Field(
        default=None,
        description="Parâmetros da tool de image generation",
    )
    mcp_tools: Optional[List[Dict[str, object]]] = Field(
        default=None,
        description="Definições de tools remotas MCP",
    )
    custom_tools: Optional[List[Dict[str, object]]] = Field(
        default=None,
        description="Ferramentas customizadas adicionais",
    )
    allowed_tools: Optional[List[str]] = Field(
        default=None,
        description="Lista de tools permitidas para tool_choice=allowed_tools",
    )
    allowed_tools_mode: str = Field(default="auto", description="Modo da restrição de allowed_tools")
    parallel_tool_calls: bool = Field(
        default=True,
        description="Habilitar paralelismo de chamadas de ferramentas",
    )
    file_ids: Optional[List[str]] = Field(
        default=None,
        description="IDs de arquivos para anexar ao container do CI nesta continuação",
    )


__all__ = ["ContinueBody"]
