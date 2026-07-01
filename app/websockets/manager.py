import uuid
from collections import defaultdict

from fastapi import WebSocket


class ConnectionManager:
    """Tracks websocket connections held by *this* process only. Multi-instance
    fan-out is handled separately by the Redis pub/sub bridge in pubsub.py."""

    def __init__(self) -> None:
        self._connections: dict[uuid.UUID, set[WebSocket]] = defaultdict(set)

    async def connect(self, branch_id: uuid.UUID, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections[branch_id].add(websocket)

    def disconnect(self, branch_id: uuid.UUID, websocket: WebSocket) -> None:
        self._connections[branch_id].discard(websocket)

    async def broadcast(self, branch_id: uuid.UUID, message: dict) -> None:
        dead: list[WebSocket] = []
        for websocket in self._connections.get(branch_id, set()):
            try:
                await websocket.send_json(message)
            except Exception:
                dead.append(websocket)
        for websocket in dead:
            self._connections[branch_id].discard(websocket)


manager = ConnectionManager()
