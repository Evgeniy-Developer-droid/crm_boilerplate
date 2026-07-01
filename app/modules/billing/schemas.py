import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.core.schemas import TimestampedReadSchema
from app.modules.billing.models import InvoiceStatus, PaymentStatus


class InvoiceBase(BaseModel):
    client_id: uuid.UUID
    scheduled_event_id: uuid.UUID | None = None
    deal_id: uuid.UUID | None = None
    line_items: list[dict] = Field(default_factory=list)
    total: Decimal
    status: InvoiceStatus = InvoiceStatus.DRAFT


class InvoiceCreate(InvoiceBase):
    pass


class InvoiceUpdate(BaseModel):
    client_id: uuid.UUID | None = None
    scheduled_event_id: uuid.UUID | None = None
    deal_id: uuid.UUID | None = None
    line_items: list[dict] | None = None
    total: Decimal | None = None
    status: InvoiceStatus | None = None


class InvoiceRead(InvoiceBase, TimestampedReadSchema):
    pass


class PaymentBase(BaseModel):
    invoice_id: uuid.UUID
    amount: Decimal
    method: str | None = None
    paid_at: datetime | None = None
    status: PaymentStatus = PaymentStatus.PENDING


class PaymentCreate(PaymentBase):
    pass


class PaymentUpdate(BaseModel):
    invoice_id: uuid.UUID | None = None
    amount: Decimal | None = None
    method: str | None = None
    paid_at: datetime | None = None
    status: PaymentStatus | None = None


class PaymentRead(PaymentBase, TimestampedReadSchema):
    pass
