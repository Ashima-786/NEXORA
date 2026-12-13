"""Authenticated WebSocket connection manager with organization-level isolation."""

import asyncio
import json
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

from fastapi import WebSocket


class WebSocketManager:
    """Manages active WebSocket connections scoped by organization and user."""

    def __init__(self) -> None:
        self._connections: dict[str, set[tuple[str, WebSocket]]] = defaultdict(set)
        self._lock = asyncio.Lock()

    async def connect(
        self, websocket: WebSocket, organization_id: str, user_id: str
    ) -> None:
        await websocket.accept()
        async with self._lock:
            self._connections[organization_id].add((user_id, websocket))

    async def disconnect(
        self, websocket: WebSocket, organization_id: str, user_id: str
    ) -> None:
        async with self._lock:
            self._connections[organization_id].discard((user_id, websocket))
            if not self._connections[organization_id]:
                self._connections.pop(organization_id, None)

    async def emit_to_org(
        self,
        organization_id: str,
        event_type: str,
        payload: dict[str, Any],
        target_user_id: str | None = None,
    ) -> None:
        message = json.dumps(
            {
                "type": event_type,
                "payload": payload,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
            default=str,
        )
        async with self._lock:
            targets = list(self._connections.get(organization_id, set()))

        stale: list[tuple[str, WebSocket]] = []
        for uid, ws in targets:
            if target_user_id and uid != target_user_id:
                continue
            try:
                await ws.send_text(message)
            except Exception:
                stale.append((uid, ws))

        if stale:
            async with self._lock:
                for item in stale:
                    self._connections[organization_id].discard(item)


ws_manager = WebSocketManager()
