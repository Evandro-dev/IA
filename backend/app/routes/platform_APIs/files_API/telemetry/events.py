from __future__ import annotations

import logging
from typing import Any, Dict, Optional

from ....telemetry.backend import BackendTelemetry

logger = logging.getLogger(__name__)


async def log_request(
    method: str,
    url: str,
    endpoint: Optional[str] = None,
    data_size: Optional[int] = None,
    operation: Optional[str] = None,
) -> None:
    try:
        payload: Dict[str, Any] = {
            "method": method,
            "url": url,
            "endpoint": endpoint or "unknown",
            "operation": operation or "request",
        }
        if data_size is not None:
            payload["data_size"] = data_size
            if data_size > 1024 * 1024:
                payload["data_size_mb"] = round(data_size / (1024 * 1024), 2)
            elif data_size > 1024:
                payload["data_size_kb"] = round(data_size / 1024, 1)
        BackendTelemetry.emit("openai.files.http.request", payload)
    except Exception as exc:
        logger.debug("Falha ao logar requisicao files: %s", exc)


async def log_response(
    method: str,
    url: str,
    status: int,
    response_data: Optional[Dict[str, Any]] = None,
    endpoint: Optional[str] = None,
    operation: Optional[str] = None,
) -> None:
    try:
        payload: Dict[str, Any] = {
            "method": method,
            "url": url,
            "endpoint": endpoint or "unknown",
            "operation": operation or "response",
            "status": status,
            "has_data": bool(response_data),
        }
        if response_data:
            if response_data.get("id"):
                payload["response_id"] = str(response_data["id"])[:8]
            if "deleted" in response_data:
                payload["deleted"] = response_data["deleted"]
            if response_data.get("object"):
                payload["object_type"] = response_data["object"]
            if isinstance(response_data.get("data"), list):
                payload["item_count"] = len(response_data["data"])
        BackendTelemetry.emit("openai.files.http.response", payload)
    except Exception as exc:
        logger.debug("Falha ao logar resposta files: %s", exc)


async def log_error(
    method: str,
    url: str,
    error: str,
    endpoint: Optional[str] = None,
    operation: Optional[str] = None,
    status_code: Optional[int] = None,
) -> None:
    try:
        payload: Dict[str, Any] = {
            "method": method,
            "url": url,
            "endpoint": endpoint or "unknown",
            "operation": operation or "error",
            "error": error[:200],
        }
        if status_code:
            payload["status_code"] = status_code
        BackendTelemetry.emit("openai.files.http.error", payload, level="error")
    except Exception as exc:
        logger.debug("Falha ao logar erro files: %s", exc)


def emit_api_error(status: int, error_detail: str, endpoint: str) -> None:
    BackendTelemetry.emit(
        "openai.files.api.error",
        {
            "status": status,
            "error": error_detail[:200],
            "endpoint": endpoint,
        },
        level="error",
    )


def emit_processing_error(error: str, status: int) -> None:
    BackendTelemetry.emit(
        "openai.files.response.processing.error",
        {
            "error": error[:200],
            "status": status,
        },
        level="error",
    )


def emit_delete_sending(file_id: str, method: str) -> None:
    BackendTelemetry.emit(
        "openai.file.delete.sending",
        {"file_id": file_id, "method": method},
    )


__all__ = [
    "emit_api_error",
    "emit_delete_sending",
    "emit_processing_error",
    "log_error",
    "log_request",
    "log_response",
]
