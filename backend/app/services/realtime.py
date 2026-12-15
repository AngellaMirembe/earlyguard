"""Real-time WebSocket Event Broadcaster."""
import asyncio
import json
from typing import Any, Dict, Set
from fastapi import WebSocket


class RealtimeHub:
    def __init__(self) -> None:
        self._connections: Set[WebSocket] = set()

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections.add(websocket)

    def disconnect(self, websocket: WebSocket) -> None:
        self._connections.discard(websocket)

    async def broadcast(self, event_type: str, payload: Dict[str, Any]) -> None:
        if not self._connections:
            return
        message = json.dumps({"event": event_type, "data": payload}, default=str)
        dead: list[WebSocket] = []
        for ws in list(self._connections):
            try:
                await ws.send_text(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)

    def broadcast_sync(self, event_type: str, payload: Dict[str, Any]) -> None:
        """Fire-and-forget broadcast callable from synchronous FastAPI routes."""
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(self.broadcast(event_type, payload))
        except RuntimeError:
            pass

    @property
    def active_connections(self) -> int:
        return len(self._connections)


realtime_hub = RealtimeHub()
