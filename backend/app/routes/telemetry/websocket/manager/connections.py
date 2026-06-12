from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import WebSocket

logger = logging.getLogger(__name__)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class ConnectionManager:
    def __init__(self) -> None:
        self.active_connections: List[WebSocket] = []
        self.connection_info: Dict[WebSocket, Dict[str, Any]] = {}

    async def connect(
        self,
        websocket: WebSocket,
        client_info: Optional[Dict[str, Any]] = None,
    ) -> None:
        await websocket.accept()
        if websocket not in self.active_connections:
            self.active_connections.append(websocket)
        now = utc_now_iso()
        self.connection_info[websocket] = {
            "connected_at": now,
            "client_info": client_info or {},
            "last_seen": now,
        }
        logger.info(
            "Telemetry WebSocket conectado. Total: %s",
            len(self.active_connections),
        )

    def disconnect(self, websocket: WebSocket) -> None:
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        self.connection_info.pop(websocket, None)
        logger.info(
            "Telemetry WebSocket desconectado. Restantes: %s",
            len(self.active_connections),
        )

    async def send_to_connection(
        self,
        message: Dict[str, Any],
        websocket: WebSocket,
    ) -> bool:
        try:
            await websocket.send_json(message)
            self.mark_seen(websocket)
            return True
        except Exception as exc:
            logger.error("Erro ao enviar mensagem WebSocket: %s", exc)
            self.disconnect(websocket)
            return False

    async def broadcast(
        self,
        message: Dict[str, Any],
        exclude: Optional[WebSocket] = None,
    ) -> None:
        disconnected: List[WebSocket] = []

        for connection in list(self.active_connections):
            if exclude and connection == exclude:
                continue

            try:
                await connection.send_json(message)
                self.mark_seen(connection)
            except Exception as exc:
                logger.error("Erro broadcast para conexao: %s", exc)
                disconnected.append(connection)

        for connection in disconnected:
            self.disconnect(connection)

    def mark_seen(self, websocket: WebSocket) -> None:
        if websocket in self.connection_info:
            self.connection_info[websocket]["last_seen"] = utc_now_iso()

    def get_connection_stats(self) -> Dict[str, Any]:
        return {
            "total_connections": len(self.active_connections),
            "connections": [
                {
                    "connected_at": info["connected_at"],
                    "last_seen": info["last_seen"],
                    "client_info": info["client_info"],
                }
                for info in self.connection_info.values()
            ],
        }


manager = ConnectionManager()


def get_websocket_manager() -> ConnectionManager:
    return manager


__all__ = ["ConnectionManager", "get_websocket_manager", "manager", "utc_now_iso"]
