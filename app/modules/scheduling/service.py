import uuid
from typing import Any

from app.core.service import CRUDService
from app.modules.scheduling.models import Resource, ScheduledEvent
from app.modules.scheduling.repository import ResourceRepository, ScheduledEventRepository
from app.websockets.events import publish_branch_event


class ResourceService(CRUDService[Resource]):
    repository_cls = ResourceRepository
    not_found_message = "Resource not found"


def _event_payload(event: ScheduledEvent) -> dict[str, Any]:
    return {
        "id": str(event.id),
        "branch_id": str(event.branch_id),
        "client_id": str(event.client_id),
        "offering_id": str(event.offering_id),
        "resource_id": str(event.resource_id) if event.resource_id else None,
        "start_at": event.start_at,
        "end_at": event.end_at,
        "status": event.status.value,
    }


class ScheduledEventService(CRUDService[ScheduledEvent]):
    repository_cls = ScheduledEventRepository
    not_found_message = "Scheduled event not found"

    async def create(self, **data: Any) -> ScheduledEvent:
        event = await super().create(**data)
        await publish_branch_event(event.branch_id, "scheduled_event.created", _event_payload(event))
        return event

    async def update(self, id: uuid.UUID, data: dict[str, Any]) -> ScheduledEvent:
        event = await super().update(id, data)
        await publish_branch_event(event.branch_id, "scheduled_event.updated", _event_payload(event))
        return event
