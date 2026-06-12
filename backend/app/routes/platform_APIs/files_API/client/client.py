from __future__ import annotations

import asyncio
from typing import Any, Dict, Optional, Union

import aiohttp
from fastapi import HTTPException

from ....telemetry.backend import BackendTelemetry
from ..config import BASE_URL, DEFAULT_HEADERS, TIMEOUT
from ..http import build_form_data, estimate_data_size, infer_operation
from ..telemetry import (
    emit_api_error,
    emit_delete_sending,
    emit_processing_error,
    log_error,
    log_request,
    log_response,
)
from ..validation import (
    SUPPORTED_FORMATS,
    SUPPORTED_MIME_TYPES,
    VALID_PURPOSES,
    validate_extension_for_purpose,
    validate_mime_type_for_purpose,
    validate_purpose,
)


class OpenAIFilesClient:
    def __init__(self) -> None:
        self.base_url = BASE_URL
        self.headers = DEFAULT_HEADERS
        self.timeout = aiohttp.ClientTimeout(total=TIMEOUT)

    async def request(
        self,
        method: str,
        endpoint: str = "",
        json_data: Optional[Dict[str, Any]] = None,
        files: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
        stream_content: bool = False,
        operation: Optional[str] = None,
    ) -> Union[Dict[str, Any], bytes]:
        url = f"{self.base_url}/{endpoint}".rstrip("/")
        data_size = estimate_data_size(json_data=json_data, files=files)
        resolved_operation = infer_operation(
            method=method,
            endpoint=endpoint,
            files=files,
            params=params,
            operation=operation,
        )

        await log_request(method, url, endpoint, data_size, resolved_operation)

        if resolved_operation == "delete" and endpoint:
            file_id = endpoint.split("/")[0]
            emit_delete_sending(file_id, method)

        async with aiohttp.ClientSession(timeout=self.timeout) as session:
            try:
                headers = self.headers.copy()
                request_kwargs: Dict[str, Any] = {"headers": headers, "params": params}

                if files:
                    request_kwargs["data"] = build_form_data(files)
                elif json_data is not None:
                    headers["Content-Type"] = "application/json"
                    request_kwargs["json"] = json_data

                async with session.request(method, url, **request_kwargs) as response:
                    if stream_content:
                        if response.status >= 400:
                            await self._handle_response(response)
                        content = await response.read()
                        await log_response(
                            method,
                            url,
                            response.status,
                            {"content_size": len(content)},
                            endpoint,
                            f"{resolved_operation}_binary",
                        )
                        return content

                    response_data = await self._handle_response(response)
                    await log_response(
                        method,
                        url,
                        response.status,
                        response_data,
                        endpoint,
                        resolved_operation,
                    )
                    return response_data

            except aiohttp.ClientError as exc:
                await log_error(method, url, str(exc), endpoint, resolved_operation)
                raise HTTPException(status_code=500, detail=f"Erro de conexao com OpenAI: {exc}")
            except asyncio.TimeoutError:
                await log_error(method, url, "Timeout", endpoint, resolved_operation, 504)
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
                return {"raw_content": await response.read()}

        except HTTPException:
            raise
        except Exception as exc:
            emit_processing_error(
                str(exc),
                response.status if hasattr(response, "status") else 0,
            )
            raise HTTPException(status_code=500, detail=f"Erro ao processar resposta da OpenAI: {exc}")

    async def list_files(self, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        BackendTelemetry.emit("openai.files.list.start", {"params": params or {}})
        result = await self.request("GET", params=params, operation="list")
        if isinstance(result, dict) and isinstance(result.get("data"), list):
            BackendTelemetry.emit("openai.files.list.response", {"count": len(result["data"])})
        return result

    async def upload_file(
        self,
        purpose: str,
        file_content: bytes,
        filename: str,
        content_type: str,
        expires_after: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        BackendTelemetry.emit(
            "openai.files.upload.start",
            {"filename": filename, "purpose": purpose, "size_bytes": len(file_content)},
        )
        files: Dict[str, Any] = {
            "purpose": purpose,
            "file": (filename, file_content, content_type),
        }
        if expires_after:
            files["expires_after"] = expires_after

        result = await self.request("POST", files=files, operation="upload")
        if isinstance(result, dict) and result.get("id"):
            BackendTelemetry.emit(
                "openai.files.upload.response",
                {
                    "file_id": str(result["id"])[:8],
                    "filename": filename,
                    "size_bytes": len(file_content),
                },
            )
        return result

    async def retrieve_file(self, file_id: str) -> Dict[str, Any]:
        BackendTelemetry.emit("openai.files.retrieve.start", {"file_id": file_id})
        return await self.request("GET", endpoint=file_id, operation="retrieve")

    async def retrieve_file_content(self, file_id: str) -> bytes:
        BackendTelemetry.emit("openai.files.content.download.start", {"file_id": file_id})
        content = await self.request(
            "GET",
            endpoint=f"{file_id}/content",
            stream_content=True,
            operation="download",
        )
        if hasattr(content, "__len__"):
            BackendTelemetry.emit(
                "openai.files.content.download.response",
                {"file_id": file_id, "content_size": len(content)},
            )
        return content

    async def delete_file(self, file_id: str) -> Dict[str, Any]:
        return await self.request("DELETE", endpoint=file_id, operation="delete")


openai_files_client = OpenAIFilesClient()

__all__ = [
    "OpenAIFilesClient",
    "SUPPORTED_FORMATS",
    "SUPPORTED_MIME_TYPES",
    "VALID_PURPOSES",
    "openai_files_client",
    "validate_extension_for_purpose",
    "validate_mime_type_for_purpose",
    "validate_purpose",
]
