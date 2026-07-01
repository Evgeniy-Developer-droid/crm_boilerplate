import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.core.schemas import TimestampedReadSchema
from app.modules.scheduling.models import ResourceType, ScheduledEventStatus


class ResourceBase(BaseModel):
    branch_id: uuid.UUID
    resource_type: ResourceType
    linked_user_id: uuid.UUID | None = None
    name: str


class ResourceCreate(ResourceBase):
    pass


class ResourceUpdate(BaseModel):
    branch_id: uuid.UUID | None = None
    resource_type: ResourceType | None = None
    linked_user_id: uuid.UUID | None = None
    name: str | None = None


class ResourceRead(ResourceBase, TimestampedReadSchema):
    pass


class ScheduledEventBase(BaseModel):
    branch_id: uuid.UUID
    client_id: uuid.UUID
    offering_id: uuid.UUID
    resource_id: uuid.UUID | None = None
    start_at: datetime
    end_at: datetime
    status: ScheduledEventStatus = ScheduledEventStatus.PENDING
    recurrence_rule: str | None = None
    notes: str | None = None
    custom_attributes: dict = Field(default_factory=dict)


class ScheduledEventCreate(ScheduledEventBase):
    pass


class ScheduledEventUpdate(BaseModel):
    branch_id: uuid.UUID | None = None
    client_id: uuid.UUID | None = None
    offering_id: uuid.UUID | None = None
    resource_id: uuid.UUID | None = None
    start_at: datetime | None = None
    end_at: datetime | None = None
    status: ScheduledEventStatus | None = None
    recurrence_rule: str | None = None
    notes: str | None = None
    custom_attributes: dict | None = None


class ScheduledEventRead(ScheduledEventBase, TimestampedReadSchema):
    pass
