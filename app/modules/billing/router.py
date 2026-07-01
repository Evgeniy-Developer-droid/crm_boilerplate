import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.security import get_current_user, require_role
from app.modules.billing.schemas import (
    InvoiceCreate,
    InvoiceRead,
    InvoiceUpdate,
    PaymentCreate,
    PaymentRead,
    PaymentUpdate,
)
from app.modules.billing.service import InvoiceService, PaymentService
from app.modules.users.models import UserRole

invoices_router = APIRouter(
    prefix="/invoices", tags=["billing"], dependencies=[Depends(get_current_user)]
)
payments_router = APIRouter(
    prefix="/payments", tags=["billing"], dependencies=[Depends(get_current_user)]
)


@invoices_router.get("", response_model=list[InvoiceRead])
async def list_invoices(
    client_id: uuid.UUID | None = None,
    deal_id: uuid.UUID | None = None,
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
) -> list[InvoiceRead]:
    return await InvoiceService(db).list(  # type: ignore[return-value]
        client_id=client_id, deal_id=deal_id, limit=limit, offset=offset
    )


@invoices_router.post("", response_model=InvoiceRead, status_code=status.HTTP_201_CREATED)
async def create_invoice(data: InvoiceCreate, db: AsyncSession = Depends(get_db)) -> InvoiceRead:
    return await InvoiceService(db).create(**data.model_dump())  # type: ignore[return-value]


@invoices_router.get("/{invoice_id}", response_model=InvoiceRead)
async def get_invoice(invoice_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> InvoiceRead:
    return await InvoiceService(db).get(invoice_id)  # type: ignore[return-value]


@invoices_router.patch("/{invoice_id}", response_model=InvoiceRead)
async def update_invoice(
    invoice_id: uuid.UUID, data: InvoiceUpdate, db: AsyncSession = Depends(get_db)
) -> InvoiceRead:
    return await InvoiceService(db).update(invoice_id, data.model_dump(exclude_unset=True))  # type: ignore[return-value]


@invoices_router.delete(
    "/{invoice_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_role(UserRole.OWNER, UserRole.ADMIN))],
)
async def delete_invoice(invoice_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> None:
    await InvoiceService(db).delete(invoice_id)


@payments_router.get("", response_model=list[PaymentRead])
async def list_payments(
    invoice_id: uuid.UUID | None = None,
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
) -> list[PaymentRead]:
    return await PaymentService(db).list(invoice_id=invoice_id, limit=limit, offset=offset)  # type: ignore[return-value]


@payments_router.post("", response_model=PaymentRead, status_code=status.HTTP_201_CREATED)
async def create_payment(data: PaymentCreate, db: AsyncSession = Depends(get_db)) -> PaymentRead:
    return await PaymentService(db).create(**data.model_dump())  # type: ignore[return-value]


@payments_router.get("/{payment_id}", response_model=PaymentRead)
async def get_payment(payment_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> PaymentRead:
    return await PaymentService(db).get(payment_id)  # type: ignore[return-value]


@payments_router.patch("/{payment_id}", response_model=PaymentRead)
async def update_payment(
    payment_id: uuid.UUID, data: PaymentUpdate, db: AsyncSession = Depends(get_db)
) -> PaymentRead:
    return await PaymentService(db).update(payment_id, data.model_dump(exclude_unset=True))  # type: ignore[return-value]


@payments_router.delete(
    "/{payment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_role(UserRole.OWNER, UserRole.ADMIN))],
)
async def delete_payment(payment_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> None:
    await PaymentService(db).delete(payment_id)
