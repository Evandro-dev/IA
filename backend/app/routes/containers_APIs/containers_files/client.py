"""
Cliente HTTP assíncrono para Containers Files API da OpenAI.

Endpoints (base /v1):
- POST   /containers/{container_id}/files
- GET    /containers/{container_id}/files
- GET    /containers/{container_id}/files/{file_id}
- GET    /containers/{container_id}/files/{file_id}/content
- DELETE /containers/{container_id}/files/{file_id}

Obs:
- Create container file aceita:
  1) multipart/form-data com campo "file" (upload direto), OU
  2) application/json com {"file_id": "file_..."} para copiar um File (Files API) para dentro do container.
"""
from __future__ import annotations

import asyncio
from typing import Any, Dict, Optional, Union

import aiohttp
from fastapi import HTTPException, UploadFile

from app.core.settings import settings

_ALLOWED_ORDER = {"asc", "desc"}


class OpenAIContainerFilesClient:
    """Cliente assíncrono para Containers Files API da OpenAI."""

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
            "User-Agent": "OpenAI-Container-Files-Proxy/1.0",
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

    def _build_url(self, container_id: str, endpoint: str = "") -> str:
        url = f"{self.base_url}/{container_id}/files"
        endpoint = (endpoint or "").lstrip("/")
        if endpoint:
            url += f"/{endpoint}"
        return url

    async def _request(
        self,
        method: str,
        url: str,
        *,
        json_data: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
        data: Any = None,
        expect_bytes: bool = False,
        is_multipart: bool = False,
    ) -> Union[Dict[str, Any], bytes]:
        session = await self._get_session()

        headers = self.headers.copy()
        if is_multipart:
            # Deixar o aiohttp definir boundary e content-type.
            headers.pop("Content-Type", None)

        try:
            async with session.request(
                method=method.upper(),
                url=url,
                headers=headers,
                json=json_data,
                params=params,
                data=data,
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
                        detail=f"OpenAI Container Files API error ({response.status}): {error_detail}",
                    )

                if expect_bytes:
                    return await response.read()

                # Se o Content-Type não for JSON, devolve bytes.
                content_type = response.headers.get("Content-Type", "")
                if "application/json" in content_type:
                    return await response.json()
                return await response.read()

        except aiohttp.ClientError as e:
            raise HTTPException(status_code=500, detail=f"Erro de conexão com OpenAI: {str(e)}")
        except asyncio.TimeoutError:
            raise HTTPException(status_code=504, detail="Timeout ao conectar com OpenAI")

    # -------------------
    # Métodos específicos
    # -------------------

    async def create_container_file(
        self,
        *,
        container_id: str,
        file: Optional[UploadFile] = None,
        file_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Cria um Container File via upload (multipart) ou copia a partir de um File ID (JSON)."""
        url = self._build_url(container_id)

        # Modo 1: upload multipart/form-data com campo 'file'
        if file is not None:
            if not file.filename:
                raise HTTPException(status_code=400, detail="File must have a filename")

            file_content = await file.read()
            filename = file.filename
            content_type = file.content_type or "application/octet-stream"

            form = aiohttp.FormData()
            form.add_field("file", file_content, filename=filename, content_type=content_type)

            resp = await self._request(
                "POST",
                url,
                data=form,
                is_multipart=True,
            )
            if isinstance(resp, (bytes, bytearray)):
                raise HTTPException(status_code=502, detail="Unexpected non-JSON response from OpenAI")
            return resp

        # Modo 2: JSON com { file_id: "file_..." }
        if file_id:
            resp = await self._request(
                "POST",
                url,
                json_data={"file_id": file_id},
            )
            if isinstance(resp, (bytes, bytearray)):
                raise HTTPException(status_code=502, detail="Unexpected non-JSON response from OpenAI")
            return resp

        raise HTTPException(status_code=400, detail="Provide either a multipart file upload or a JSON body with file_id")

    async def list_container_files(
        self,
        *,
        container_id: str,
        limit: int = 20,
        order: str = "desc",
        after: Optional[str] = None,
    ) -> Dict[str, Any]:
        if order not in _ALLOWED_ORDER:
            raise HTTPException(status_code=422, detail="order inválido. Use 'asc' ou 'desc'.")

        params: Dict[str, Any] = {"limit": limit, "order": order}
        if after:
            params["after"] = after

        resp = await self._request("GET", self._build_url(container_id), params=params)
        if isinstance(resp, (bytes, bytearray)):
            raise HTTPException(status_code=502, detail="Unexpected non-JSON response from OpenAI")
        return resp

    async def retrieve_container_file(self, *, container_id: str, file_id: str) -> Dict[str, Any]:
        url = self._build_url(container_id, file_id)
        resp = await self._request("GET", url)
        if isinstance(resp, (bytes, bytearray)):
            raise HTTPException(status_code=502, detail="Unexpected non-JSON response from OpenAI")
        return resp

    async def retrieve_container_file_content(self, *, container_id: str, file_id: str) -> bytes:
        url = f"{self._build_url(container_id, file_id)}/content"
        resp = await self._request("GET", url, expect_bytes=True)
        if isinstance(resp, dict):
            raise HTTPException(status_code=502, detail="Unexpected JSON response from OpenAI")
        return resp

    async def delete_container_file(self, *, container_id: str, file_id: str) -> Dict[str, Any]:
        url = self._build_url(container_id, file_id)
        resp = await self._request("DELETE", url)
        if isinstance(resp, (bytes, bytearray)):
            raise HTTPException(status_code=502, detail="Unexpected non-JSON response from OpenAI")
        return resp


# Instância global do cliente
openai_container_files_client = OpenAIContainerFilesClient()