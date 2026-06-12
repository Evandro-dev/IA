from __future__ import annotations

import asyncio
from typing import Any, Dict, Optional, Union

import aiohttp
from fastapi import HTTPException

from ..config import BASE_URL, DEFAULT_HEADERS, TIMEOUT
from ..http import build_form_data, build_url, estimate_data_size
from ..telemetry import (
    emit_api_error,
    emit_processing_error,
    log_error,
    log_request,
    log_response,
)
from ..validation import (
    DEFAULT_EXPIRATION,
    MAX_PART_SIZE,
    MAX_UPLOAD_SIZE,
    SUPPORTED_FORMATS,
    SUPPORTED_MIME_TYPES,
    VALID_PURPOSES,
    validate_extension_for_purpose,
    validate_mime_type_for_purpose,
    validate_purpose,
)


class OpenAIClient:
    def __init__(self) -> None:
        self.base_url = BASE_URL
        self.headers = DEFAULT_HEADERS
        self.timeout = aiohttp.ClientTimeout(total=TIMEOUT)

    async def post(
        self,
        endpoint: str = "",
        json_data: Optional[Dict[str, Any]] = None,
        files: Optional[Dict[str, Any]] = None,
        operation: Optional[str] = None,
    ) -> Union[Dict[str, Any], bytes]:
        del operation

        url = build_url(self.base_url, endpoint)
        data_size = estimate_data_size(json_data=json_data, files=files)
        await log_request("POST", url, data_size, endpoint)

        async with aiohttp.ClientSession(timeout=self.timeout) as session:
            try:
                headers = self.headers.copy()
                if files:
                    async with session.post(
                        url,
                        headers=headers,
                        data=build_form_data(files),
                    ) as response:
                        response_data = await self._handle_response(response)
                        await log_response(
                            "POST",
                            url,
                            response.status,
                            response_data if isinstance(response_data, dict) else None,
                            endpoint,
                        )
                        return response_data

                headers["Content-Type"] = "application/json"
                async with session.post(url, headers=headers, json=json_data) as response:
                    response_data = await self._handle_response(response)
                    await log_response("POST", url, response.status, response_data, endpoint)
                    return response_data

            except aiohttp.ClientError as exc:
                await log_error("POST", url, str(exc), endpoint)
                raise HTTPException(status_code=500, detail=f"Erro de conexao com OpenAI: {exc}")
            except asyncio.TimeoutError:
                await log_error("POST", url, "Timeout", endpoint, 504)
                raise HTTPException(status_code=504, detail="Timeout ao conectar com OpenAI")

    async def delete(self, endpoint: str = "") -> Union[Dict[str, Any], bytes]:
        url = build_url(self.base_url, endpoint)
        await log_request("DELETE", url, endpoint=endpoint)

        async with aiohttp.ClientSession(timeout=self.timeout) as session:
            try:
                headers = self.headers.copy()
                headers["Content-Type"] = "application/json"
                async with session.delete(url, headers=headers) as response:
                    response_data = await self._handle_response(response)
                    await log_response("DELETE", url, response.status, response_data, endpoint)
                    return response_data
            except aiohttp.ClientError as exc:
                await log_error("DELETE", url, str(exc), endpoint)
                raise HTTPException(status_code=500, detail=f"Erro de conexao com OpenAI: {exc}")
            except asyncio.TimeoutError:
                await log_error("DELETE", url, "Timeout", endpoint, 504)
                raise HTTPException(status_code=504, detail="Timeout ao conectar com OpenAI")

    async def _handle_response(self, response) -> Dict[str, Any]:
        try:
            response_text = await response.text()
            if response.status >= 400:
                try:
                    error_data = await response.json()
                    error_detail = error_data.get("error", {}).get("message", "Erro desconhecido")
                except Exception:
                    error_detail = response_text[:500]

                endpoint = response.url.path if hasattr(response.url, "path") else "unknown"
                emit_api_error(response.status, error_detail, endpoint)
                raise HTTPException(
                    status_code=response.status,
                    detail=f"OpenAI API error ({response.status}): {error_detail}",
                )

            try:
                return await response.json()
            except Exception:
                return {"content": await response.read()}

        except HTTPException:
            raise
        except Exception as exc:
            emit_processing_error(
                str(exc),
                response.status if hasattr(response, "status") else 0,
            )
            raise HTTPException(status_code=500, detail=f"Erro ao processar resposta da OpenAI: {exc}")


openai_client = OpenAIClient()

__all__ = [
    "DEFAULT_EXPIRATION",
    "MAX_PART_SIZE",
    "MAX_UPLOAD_SIZE",
    "OpenAIClient",
    "SUPPORTED_FORMATS",
    "SUPPORTED_MIME_TYPES",
    "VALID_PURPOSES",
    "openai_client",
    "validate_extension_for_purpose",
    "validate_mime_type_for_purpose",
    "validate_purpose",
]
