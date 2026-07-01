import uuid

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect, status

from app.core.security import decode_token
from app.websockets.manager import manager

router = APIRouter()


@router.websocket("/ws/branches/{branch_id}")
async def branch_events_ws(websocket: WebSocket, branch_id: uuid.UUID, token: str = Query(...)) -> None:
    """Broadcast-only channel for branch staff: new/updated/cancelled bookings land here
    in real time. Auth is the same JWT access token used for the REST API, passed as a
    query param since browsers can't set custom headers on a WebSocket handshake."""
    try:
        decode_token(token, "access")
    except Exception:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await manager.connect(branch_id, websocket)
    try:
        while True:
            await websocket.receive_text()  # keep the connection alive; nothing is read from clients
    except WebSocketDisconnect:
        pass
    finally:
        manager.disconnect(branch_id, websocket)
