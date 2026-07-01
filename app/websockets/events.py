import json
import uuid
from typing import Any

from app.core.redis import get_redis

BRANCH_EVENTS_CHANNEL_PREFIX = "branch-events:"


async def publish_branch_event(branch_id: uuid.UUID, event_type: str, payload: dict[str, Any]) -> None:
    message = json.dumps({"event_type": event_type, "payload": payload}, default=str)
    await get_redis().publish(f"{BRANCH_EVENTS_CHANNEL_PREFIX}{branch_id}", message)
