from app.core.repository import BaseRepository
from app.modules.notifications.models import CommunicationLog, NotificationTemplate


class NotificationTemplateRepository(BaseRepository[NotificationTemplate]):
    model = NotificationTemplate


class CommunicationLogRepository(BaseRepository[CommunicationLog]):
    model = CommunicationLog
