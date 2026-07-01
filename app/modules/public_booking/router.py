import uuid
from datetime import date

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.modules.public_booking.rate_limit import rate_limit
from app.modules.public_booking.schemas import (
    AvailabilitySlot,
    PublicBookingRead,
    PublicBookingRequest,
    PublicOfferingRead,
)
from app.modules.public_booking.service import PublicBookingService

router = APIRouter(
    prefix="/public/{branch_slug}", tags=["public-booking"], dependencies=[Depends(rate_limit)]
)


@router.get("/offerings", response_model=list[PublicOfferingRead])
async def list_public_offerings(
    branch_slug: str, db: AsyncSession = Depends(get_db)
) -> list[PublicOfferingRead]:
    service = PublicBookingService(db)
    branch = await service.get_branch_by_slug(branch_slug)
    return await service.list_offerings(branch)  # type: ignore[return-value]


@router.get("/availability", response_model=list[AvailabilitySlot])
async def get_public_availability(
    branch_slug: str, offering_id: uuid.UUID, target_date: date, db: AsyncSession = Depends(get_db)
) -> list[AvailabilitySlot]:
    service = PublicBookingService(db)
    branch = await service.get_branch_by_slug(branch_slug)
    offering = await service.get_offering(branch, offering_id)
    slots = await service.list_availability(branch, offering, target_date)
    return [AvailabilitySlot(start_at=start, end_at=end) for start, end in slots]


@router.post("/bookings", response_model=PublicBookingRead, status_code=status.HTTP_201_CREATED)
async def create_public_booking(
    branch_slug: str, data: PublicBookingRequest, db: AsyncSession = Depends(get_db)
) -> PublicBookingRead:
    service = PublicBookingService(db)
    branch = await service.get_branch_by_slug(branch_slug)
    event = await service.create_booking(
        branch=branch,
        offering_id=data.offering_id,
        start_at=data.start_at,
        client_full_name=data.client_full_name,
        client_phone=data.client_phone,
        client_email=data.client_email,
    )
    return event  # type: ignore[return-value]
