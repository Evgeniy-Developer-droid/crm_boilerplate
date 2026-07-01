import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.core.schemas import TimestampedReadSchema
from app.modules.notifications.models import (
    CommunicationStatus,
    NotificationChannelType,
    NotificationEventType,
)


class NotificationTemplateBase(BaseModel):
    organization_id: uuid.UUID
    channel: NotificationChannelType
    event_type: NotificationEventType
    language: str = Field(min_length=2, max_length=5)
    body_template: str


class NotificationTemplateCreate(NotificationTemplateBase):
    pass


class NotificationTemplateUpdate(BaseModel):
    channel: NotificationChannelType | None = None
    event_type: NotificationEventType | None = None
    language: str | None = Field(default=None, min_length=2, max_length=5)
    body_template: str | None = None


class NotificationTemplateRead(NotificationTemplateBase, TimestampedReadSchema):
    pass


class CommunicationLogRead(TimestampedReadSchema):
    organization_id: uuid.UUID
    channel: NotificationChannelType
    event_type: NotificationEventType
    recipient: str
    body: str
    status: CommunicationStatus
    related_entity_type: str | None
    related_entity_id: uuid.UUID | None
    sent_at: datetime | None
