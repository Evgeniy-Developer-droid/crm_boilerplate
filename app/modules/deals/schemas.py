import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel

from app.core.schemas import TimestampedReadSchema
from app.modules.deals.models import DealStatus


class DealBase(BaseModel):
    client_id: uuid.UUID
    pipeline_stage: str
    value: Decimal | None = None
    assigned_to_user_id: uuid.UUID | None = None
    expected_close_at: datetime | None = None
    status: DealStatus = DealStatus.OPEN


class DealCreate(DealBase):
    pass


class DealUpdate(BaseModel):
    client_id: uuid.UUID | None = None
    pipeline_stage: str | None = None
    value: Decimal | None = None
    assigned_to_user_id: uuid.UUID | None = None
    expected_close_at: datetime | None = None
    status: DealStatus | None = None


class DealRead(DealBase, TimestampedReadSchema):
    pass
