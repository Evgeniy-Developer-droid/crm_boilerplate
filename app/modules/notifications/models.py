import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.base import Base, TimestampMixin, UUIDMixin
from app.modules.organizations.models import Organization


class NotificationChannelType(str, enum.Enum):
    EMAIL = "email"
    SMS = "sms"
    TELEGRAM = "telegram"
    VIBER = "viber"


class NotificationEventType(str, enum.Enum):
    BOOKING_CONFIRMED = "booking_confirmed"
    REMINDER_24H = "reminder_24h"
    REMINDER_1H = "reminder_1h"


class CommunicationStatus(str, enum.Enum):
    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"


class NotificationTemplate(UUIDMixin, TimestampMixin, Base):
    """One template per (channel, event_type, language). Selected at dispatch time by
    Client.preferred_language, falling back to Organization.default_language."""

    __tablename__ = "notification_templates"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    channel: Mapped[NotificationChannelType] = mapped_column(
        SAEnum(NotificationChannelType, name="notification_channel_type", native_enum=False), nullable=False
    )
    event_type: Mapped[NotificationEventType] = mapped_column(
        SAEnum(NotificationEventType, name="notification_event_type", native_enum=False), nullable=False
    )
    language: Mapped[str] = mapped_column(String(5), nullable=False)
    body_template: Mapped[str] = mapped_column(String(2000), nullable=False)

    organization: Mapped["Organization"] = relationship()


class CommunicationLog(UUIDMixin, TimestampMixin, Base):
    """Audit trail of every notification actually dispatched (or attempted)."""

    __tablename__ = "communication_logs"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    channel: Mapped[NotificationChannelType] = mapped_column(
        SAEnum(NotificationChannelType, name="notification_channel_type", native_enum=False), nullable=False
    )
    event_type: Mapped[NotificationEventType] = mapped_column(
        SAEnum(NotificationEventType, name="notification_event_type", native_enum=False), nullable=False
    )
    recipient: Mapped[str] = mapped_column(String(255), nullable=False)
    body: Mapped[str] = mapped_column(String(2000), nullable=False)
    status: Mapped[CommunicationStatus] = mapped_column(
        SAEnum(CommunicationStatus, name="communication_status", native_enum=False),
        nullable=False,
        default=CommunicationStatus.PENDING,
    )
    related_entity_type: Mapped[str | None] = mapped_column(String(100))
    related_entity_id: Mapped[uuid.UUID | None] = mapped_column(PG_UUID(as_uuid=True))
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    organization: Mapped["Organization"] = relationship()
