import logging
from abc import ABC, abstractmethod

from app.modules.notifications.models import NotificationChannelType

logger = logging.getLogger("notifications")


class NotificationChannel(ABC):
    """Common send() interface every channel implements. A vertical swaps the default
    LoggingChannel for a real provider adapter (TurboSMS, a Telegram bot, an SMTP client)
    without touching the dispatch logic in app/workers/tasks.py."""

    @abstractmethod
    async def send(self, recipient: str, body: str) -> bool:
        """Returns True on success. Never raises — failures are reported via the return value
        so the caller can record CommunicationLog.status without a try/except per channel."""


class LoggingChannel(NotificationChannel):
    """Default no-op implementation: logs instead of actually sending."""

    def __init__(self, channel_name: str) -> None:
        self.channel_name = channel_name

    async def send(self, recipient: str, body: str) -> bool:
        logger.info("[%s] -> %s: %s", self.channel_name, recipient, body)
        return True


CHANNEL_REGISTRY: dict[NotificationChannelType, NotificationChannel] = {
    NotificationChannelType.EMAIL: LoggingChannel("email"),
    NotificationChannelType.SMS: LoggingChannel("sms"),
    NotificationChannelType.TELEGRAM: LoggingChannel("telegram"),
    NotificationChannelType.VIBER: LoggingChannel("viber"),
}
