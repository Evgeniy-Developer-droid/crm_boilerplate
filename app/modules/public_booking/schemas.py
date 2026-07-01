import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, EmailStr

from app.modules.scheduling.models import ScheduledEventStatus


class PublicOfferingRead(BaseModel):
    id: uuid.UUID
    title: str
    description: str | None
    price: Decimal | None
    duration_minutes: int | None


class AvailabilitySlot(BaseModel):
    start_at: datetime
    end_at: datetime


class PublicBookingRequest(BaseModel):
    offering_id: uuid.UUID
    start_at: datetime
    client_full_name: str
    client_phone: str
    client_email: EmailStr | None = None


class PublicBookingRead(BaseModel):
    id: uuid.UUID
    start_at: datetime
    end_at: datetime
    status: ScheduledEventStatus

    model_config = {"from_attributes": True}
