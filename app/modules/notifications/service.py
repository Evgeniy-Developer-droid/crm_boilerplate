from app.core.service import CRUDService
from app.modules.notifications.models import CommunicationLog, NotificationTemplate
from app.modules.notifications.repository import CommunicationLogRepository, NotificationTemplateRepository


class NotificationTemplateService(CRUDService[NotificationTemplate]):
    repository_cls = NotificationTemplateRepository
    not_found_message = "Notification template not found"


class CommunicationLogService(CRUDService[CommunicationLog]):
    repository_cls = CommunicationLogRepository
    not_found_message = "Communication log not found"
