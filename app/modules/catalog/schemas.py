import uuid
from decimal import Decimal

from pydantic import BaseModel, Field

from app.core.schemas import TimestampedReadSchema
from app.modules.catalog.models import OfferingStatus


class OfferingBase(BaseModel):
    branch_id: uuid.UUID
    title: str
    description: str | None = None
    category: str | None = None
    price: Decimal | None = None
    duration_minutes: int | None = None
    status: OfferingStatus = OfferingStatus.ACTIVE
    custom_attributes: dict = Field(default_factory=dict)


class OfferingCreate(OfferingBase):
    pass


class OfferingUpdate(BaseModel):
    branch_id: uuid.UUID | None = None
    title: str | None = None
    description: str | None = None
    category: str | None = None
    price: Decimal | None = None
    duration_minutes: int | None = None
    status: OfferingStatus | None = None
    custom_attributes: dict | None = None


class OfferingRead(OfferingBase, TimestampedReadSchema):
    pass
