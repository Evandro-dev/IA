from __future__ import annotations

import asyncio
import logging
import threading
from typing import Any, Dict, Optional

from ...websocket import get_websocket_manager
from ..formatter import format_backend_payload

logger = logging.getLogger(__name__)


class BackendTelemetry:
    @staticmethod
    def _format_payload(
        event: str,
        data: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        return format_backend_payload(event, data)

    @staticmethod
    async def _send_via_websocket(
        event: str,
        data: Optional[Dict[str, Any]] = None,
    ) -> None:
        try:
            message = {
                "type": "telemetry",
                **BackendTelemetry._format_payload(event, data),
            }
            await get_websocket_manager().broadcast(message)

            if logger.isEnabledFor(logging.DEBUG):
                logger.debug("WebSocket emit: %s", event)
        except Exception:
            pass

    @staticmethod
    def emit(
        event: str,
        data: Optional[Dict[str, Any]] = None,
        level: str = "info",
    ) -> None:
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                asyncio.create_task(BackendTelemetry._send_via_websocket(event, data))
            else:
                thread = threading.Thread(
                    target=lambda: asyncio.run(
                        BackendTelemetry._send_via_websocket(event, data)
                    ),
                    daemon=True,
                )
                thread.start()
        except Exception:
            pass

        if level == "error":
            logger.error("[TELEMETRY ERROR] %s: %s", event, data)

    @staticmethod
    def log_upload_create(upload_id: str, filename: str, size_bytes: int) -> None:
        BackendTelemetry.emit(
            "openai.upload.create.start",
            {
                "upload_id": upload_id[:8],
                "filename": filename[:30],
                "size_mb": round(size_bytes / 1024 / 1024, 2),
            },
        )

    @staticmethod
    def log_upload_part_added(
        upload_id: str,
        part_index: int,
        part_id: str,
        bytes_sent: int,
    ) -> None:
        BackendTelemetry.emit(
            "openai.upload.part.added",
            {
                "upload_id": upload_id[:8],
                "part": f"{part_index}",
                "part_id": part_id[:8] if part_id else "",
                "size_kb": round(bytes_sent / 1024, 1),
            },
        )

    @staticmethod
    def log_upload_complete(
        upload_id: str,
        file_id: str,
        total_bytes: int,
        parts_count: int,
    ) -> None:
        BackendTelemetry.emit(
            "openai.upload.complete",
            {
                "upload_id": upload_id[:8],
                "file_id": file_id[:8],
                "total_mb": round(total_bytes / 1024 / 1024, 2),
                "parts": f"{parts_count}",
            },
        )

    @staticmethod
    def log_error(
        operation: str,
        error: Exception,
        context: Optional[Dict[str, Any]] = None,
    ) -> None:
        error_context = {
            "operation": operation,
            "error": str(error)[:100],
        }
        if context:
            error_context.update(
                {key: value for key, value in context.items() if value is not None}
            )

        BackendTelemetry.emit(
            f"openai.error.{operation}",
            error_context,
            level="error",
        )

    @staticmethod
    def log_backend_operation(
        operation: str,
        status: str = "completed",
        **kwargs: Any,
    ) -> None:
        BackendTelemetry.emit(
            f"backend.operation.{operation}",
            {
                "status": status,
                **kwargs,
            },
        )


emit_telemetry = BackendTelemetry.emit
log_upload_create = BackendTelemetry.log_upload_create
log_upload_part_added = BackendTelemetry.log_upload_part_added
log_upload_complete = BackendTelemetry.log_upload_complete
log_error = BackendTelemetry.log_error
log_backend_operation = BackendTelemetry.log_backend_operation


__all__ = [
    "BackendTelemetry",
    "emit_telemetry",
    "log_backend_operation",
    "log_error",
    "log_upload_complete",
    "log_upload_create",
    "log_upload_part_added",
]
