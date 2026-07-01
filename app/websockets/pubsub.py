import asyncio
import json
import logging
import uuid

from app.core.redis import get_redis
from app.websockets.events import BRANCH_EVENTS_CHANNEL_PREFIX
from app.websockets.manager import manager

logger = logging.getLogger("websockets.pubsub")


async def branch_events_listener() -> None:
    """Bridges Redis pub/sub to locally-connected websockets, so a broadcast triggered
    on one api instance reaches clients connected to any other instance. Run as a
    background task for the lifetime of the FastAPI app (see app/main.py lifespan)."""
    redis_client = get_redis()
    pubsub = redis_client.pubsub()
    await pubsub.psubscribe(f"{BRANCH_EVENTS_CHANNEL_PREFIX}*")
    try:
        async for message in pubsub.listen():
            if message["type"] != "pmessage":
                continue
            try:
                channel: str = message["channel"]
                branch_id = uuid.UUID(channel.removeprefix(BRANCH_EVENTS_CHANNEL_PREFIX))
                data = json.loads(message["data"])
                await manager.broadcast(branch_id, data)
            except Exception:
                logger.exception("Failed to process branch event message: %r", message)
    except asyncio.CancelledError:
        raise
    finally:
        await pubsub.punsubscribe()
        await pubsub.close()
