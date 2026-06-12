"""
Cliente HTTP para integração com a Containers API da OpenAI.
APENAS para operações básicas de containers (não inclui Containers Files).

Compatível com (base /v1):
- POST   /containers
- GET    /containers
- GET    /containers/{container_id}
- DELETE /containers/{container_id}
"""
from __future__ import annotations

import asyncio
from typing import Any, Dict, List, Optional

import aiohttp
from fastapi import HTTPException

from app.core.settings import settings


_ALLOWED_MEMORY_LIMITS = {"1g", "4g", "16g", "64g"}
_ALLOWED_ORDER = {"asc", "desc"}


class OpenAIContainersClient:
    """Cliente assíncrono para Containers API da OpenAI (somente containers)."""

    def __init__(self) -> None:
        base = str(settings.OPENAI_API_BASE_URL).rstrip("/")
        # A API oficial usa o prefixo /v1.
        if not base.endswith("/v1"):
            base = base + "/v1"

        self.base_url = base + "/containers"
        self.timeout = aiohttp.ClientTimeout(total=60.0)
        self._session: Optional[aiohttp.ClientSession] = None

    def _get_api_key(self) -> str:
        return settings.OPENAI_API_KEY.get_secret_value()

    @property
    def headers(self) -> Dict[str, str]:
        h = {
            "Authorization": f"Bearer {self._get_api_key()}",
            "User-Agent": "OpenAI-Containers-Proxy/1.0",
            "Content-Type": "application/json",
        }

        # Opcional: se você usa Project-scoped keys/headers, pode enviar OpenAI-Project.
        project = getattr(settings, "OPENAI_PROJECT_ID", None)
        if project:
            h["OpenAI-Project"] = str(project)

        return h

    async def _get_session(self) -> aiohttp.ClientSession:
        if self._session and not self._session.closed:
            return self._session
        self._session = aiohttp.ClientSession(timeout=self.timeout)
        return self._session

    async def aclose(self) -> None:
        """Fechar sessão no shutdown do FastAPI."""
        if self._session and not self._session.closed:
            await self._session.close()

    def _build_url(self, endpoint: str = "") -> str:
        endpoint = (endpoint or "").lstrip("/")
        return f"{self.base_url}/{endpoint}" if endpoint else self.base_url

    async def request(
        self,
        method: str,
        endpoint: str = "",
        json_data: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        url = self._build_url(endpoint)
        session = await self._get_session()

        try:
            async with session.request(
                method=method.upper(),
                url=url,
                headers=self.headers,
                json=json_data,
                params=params,
            ) as response:
                if response.status >= 400:
                    try:
                        error_data = await response.json()
                        error_detail = (
                            error_data.get("error", {}).get("message")
                            or error_data.get("message")
                            or "Erro desconhecido"
                        )
                    except Exception:
                        error_detail = await response.text()

                    raise HTTPException(
                        status_code=response.status,
                        detail=f"OpenAI Containers API error ({response.status}): {error_detail}",
                    )

                return await response.json()

        except aiohttp.ClientError as e:
            raise HTTPException(status_code=500, detail=f"Erro de conexão com OpenAI: {str(e)}")
        except asyncio.TimeoutError:
            raise HTTPException(status_code=504, detail="Timeout ao conectar com OpenAI")

    # -------------------
    # Métodos específicos
    # -------------------

    async def list_containers(
        self,
        *,
        limit: int = 20,
        order: str = "desc",
        after: Optional[str] = None,
        name: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Lista containers (paginação por `after`) e filtro opcional por `name`."""
        if order not in _ALLOWED_ORDER:
            raise HTTPException(status_code=422, detail="order inválido. Use 'asc' ou 'desc'.")

        params: Dict[str, Any] = {"limit": limit, "order": order}
        if after:
            params["after"] = after
        if name:
            params["name"] = name

        return await self.request("GET", params=params)

    async def create_container(
        self,
        *,
        name: str,
        expires_after: Optional[Dict[str, Any]] = None,
        file_ids: Optional[List[str]] = None,
        memory_limit: str = "1g",
        network_policy: Optional[Dict[str, Any]] = None,
        skills: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """Cria um novo container."""
        mem = str(memory_limit).strip().lower()
        if mem not in _ALLOWED_MEMORY_LIMITS:
            raise HTTPException(
                status_code=422,
                detail="memory_limit inválido. Use um destes: 1g, 4g, 16g, 64g.",
            )

        data: Dict[str, Any] = {"name": name, "memory_limit": mem}

        if expires_after:
            data["expires_after"] = expires_after

        if file_ids:
            # remove duplicatas, mantém ordem
            data["file_ids"] = list(dict.fromkeys(file_ids))

        if network_policy:
            data["network_policy"] = network_policy

        if skills:
            data["skills"] = skills

        return await self.request("POST", json_data=data)

    async def retrieve_container(self, container_id: str) -> Dict[str, Any]:
        return await self.request("GET", endpoint=container_id)

    async def delete_container(self, container_id: str) -> Dict[str, Any]:
        return await self.request("DELETE", endpoint=container_id)


# Instância global do cliente
openai_containers_client = OpenAIContainersClient()