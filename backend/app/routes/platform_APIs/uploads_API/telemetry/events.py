from __future__ import annotations

import logging
from typing import Any, Dict, Optional

from ....telemetry.backend import BackendTelemetry

logger = logging.getLogger(__name__)


async def log_request(
    method: str,
    url: str,
    data_size: Optional[int] = None,
    endpoint: Optional[str] = None,
) -> None:
    try:
        payload: Dict[str, Any] = {
            "method": method,
            "url": url,
            "endpoint": endpoint or "unknown",
        }
        if data_size is not None:
            payload["data_size"] = data_size
            if data_size > 1024 * 1024:
                payload["data_size_mb"] = round(data_size / (1024 * 1024), 2)
            elif data_size > 1024:
                payload["data_size_kb"] = round(data_size / 1024, 1)
        BackendTelemetry.emit("openai.http.request", payload)
    except Exception as exc:
        logger.debug("Falha ao logar requisicao uploads: %s", exc)


async def log_response(
    method: str,
    url: str,
    status: int,
    response_data: Optional[Dict[str, Any]] = None,
    endpoint: Optional[str] = None,
) -> None:
    try:
        payload: Dict[str, Any] = {
            "method": method,
            "url": url,
            "endpoint": endpoint or "unknown",
            "status": status,
            "has_data": bool(response_data),
        }
        if response_data:
            if response_data.get("id"):
                payload["response_id"] = str(response_data["id"])[:8]
            if response_data.get("status"):
                payload["response_status"] = response_data["status"]
            file_data = response_data.get("file")
            if isinstance(file_data, dict) and file_data.get("id"):
                payload["file_id"] = str(file_data["id"])[:8]
        BackendTelemetry.emit("openai.http.response", payload)
    except Exception as exc:
        logger.debug("Falha ao logar resposta uploads: %s", exc)


async def log_error(
    method: str,
    url: str,
    error: str,
    endpoint: Optional[str] = None,
    status_code: Optional[int] = None,
) -> None:
    try:
        payload: Dict[str, Any] = {
            "method": method,
            "url": url,
            "endpoint": endpoint or "unknown",
            "error": error[:200],
        }
        if status_code:
            payload["status_code"] = status_code
        BackendTelemetry.emit("openai.http.error", payload, level="error")
    except Exception as exc:
        logger.debug("Falha ao logar erro uploads: %s", exc)


def emit_api_error(status: int, error_detail: str, endpoint: str) -> None:
    BackendTelemetry.emit(
        "openai.api.error",
        {
            "status": status,
            "error": error_detail[:200],
            "endpoint": endpoint,
        },
        level="error",
    )


def emit_processing_error(error: str, status: int) -> None:
    BackendTelemetry.emit(
        "openai.response.processing.error",
        {
            "error": error[:200],
            "status": status,
        },
        level="error",
    )


__all__ = [
    "emit_api_error",
    "emit_processing_error",
    "log_error",
    "log_request",
    "log_response",
]
