"""
POST endpoint para criar um novo container.
OpenAI: POST /v1/containers
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, field_validator

from ...client import openai_containers_client

router = APIRouter()

_ALLOWED_MEMORY_LIMITS = {"1g", "4g", "16g", "64g"}


class ExpiresAfter(BaseModel):
    """Configuração de expiração do container."""

    anchor: str = Field(..., description="Âncora de tempo (ex.: 'last_active_at').")
    minutes: int = Field(..., ge=1, description="Minutos após a âncora para expiração.")


class CreateContainerRequest(BaseModel):
    """Request body para criar container (compatível com OpenAI Containers API)."""

    name: str = Field(..., min_length=1, description="Nome do container (obrigatório).")
    expires_after: Optional[ExpiresAfter] = Field(None, description="Configuração de expiração.")
    file_ids: Optional[List[str]] = Field(None, description="IDs de arquivos a copiar para o container.")
    memory_limit: Optional[str] = Field("1g", description="Limite de memória (1g, 4g, 16g, 64g).")

    network_policy: Optional[Dict[str, Any]] = Field(
        None, description="Política de rede do container ('disabled' ou 'allowlist')."
    )
    skills: Optional[List[Dict[str, Any]]] = Field(
        None, description="Skills disponíveis no container (skill_reference ou inline)."  # validação detalhada é do OpenAI
    )

    @field_validator("memory_limit")
    @classmethod
    def validate_memory_limit(cls, v: Optional[str]) -> str:
        if not v:
            return "1g"
        vv = str(v).strip().lower()
        if vv not in _ALLOWED_MEMORY_LIMITS:
            raise ValueError("memory_limit inválido. Use um destes: 1g, 4g, 16g, 64g.")
        return vv

    @field_validator("expires_after")
    @classmethod
    def validate_expires_after_anchor(cls, v: Optional[ExpiresAfter]) -> Optional[ExpiresAfter]:
        if v and v.anchor != "last_active_at":
            raise ValueError("Atualmente apenas 'last_active_at' é suportado como âncora.")
        return v

    @field_validator("file_ids")
    @classmethod
    def dedupe_file_ids(cls, v: Optional[List[str]]) -> Optional[List[str]]:
        if not v:
            return v
        return list(dict.fromkeys(v))


@router.post(
    "/containers",
    summary="Create a new container",
    description="Creates a new container (proxy para OpenAI Containers API).",
    response_description="The created container object",
    tags=["containers"],
)
async def create_container(request: CreateContainerRequest) -> Dict[str, Any]:
    try:
        data = request.model_dump(exclude_none=True)

        return await openai_containers_client.create_container(
            name=data["name"],
            expires_after=data.get("expires_after"),
            file_ids=data.get("file_ids"),
            memory_limit=data.get("memory_limit", "1g"),
            network_policy=data.get("network_policy"),
            skills=data.get("skills"),
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating container in OpenAI: {str(e)}")