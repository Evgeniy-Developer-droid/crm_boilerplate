from app.core.repository import BaseRepository
from app.modules.scheduling.models import Resource, ScheduledEvent


class ResourceRepository(BaseRepository[Resource]):
    model = Resource


class ScheduledEventRepository(BaseRepository[ScheduledEvent]):
    model = ScheduledEvent
