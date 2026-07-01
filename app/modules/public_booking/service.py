import uuid
from datetime import date as date_type
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError
from app.modules.catalog.models import Offering, OfferingStatus
from app.modules.clients.models import Client
from app.modules.organizations.models import Branch
from app.modules.public_booking.availability import compute_available_slots
from app.modules.scheduling.models import ScheduledEvent, ScheduledEventStatus
from app.modules.scheduling.service import ScheduledEventService


class PublicBookingService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_branch_by_slug(self, slug: str) -> Branch:
        result = await self.session.execute(select(Branch).where(Branch.slug == slug))
        branch = result.scalar_one_or_none()
        if branch is None:
            raise NotFoundError("Branch not found")
        return branch

    async def list_offerings(self, branch: Branch) -> list[Offering]:
        result = await self.session.execute(
            select(Offering).where(Offering.branch_id == branch.id, Offering.status == OfferingStatus.ACTIVE)
        )
        return list(result.scalars().all())

    async def get_offering(self, branch: Branch, offering_id: uuid.UUID) -> Offering:
        offering = await self.session.get(Offering, offering_id)
        if offering is None or offering.branch_id != branch.id or offering.status != OfferingStatus.ACTIVE:
            raise NotFoundError("Offering not found")
        return offering

    async def list_availability(
        self, branch: Branch, offering: Offering, target_date: date_type
    ) -> list[tuple[datetime, datetime]]:
        return await compute_available_slots(self.session, branch, offering, target_date)

    async def _find_or_create_client(
        self, branch: Branch, full_name: str, phone: str, email: str | None
    ) -> Client:
        result = await self.session.execute(
            select(Client).where(Client.branch_id == branch.id, Client.phone == phone)
        )
        client = result.scalar_one_or_none()
        if client is not None:
            return client
        client = Client(branch_id=branch.id, full_name=full_name, phone=phone, email=email)
        self.session.add(client)
        await self.session.flush()
        return client

    async def create_booking(
        self,
        branch: Branch,
        offering_id: uuid.UUID,
        start_at: datetime,
        client_full_name: str,
        client_phone: str,
        client_email: str | None,
    ) -> ScheduledEvent:
        offering = await self.get_offering(branch, offering_id)
        if offering.duration_minutes is None:
            raise ConflictError("This offering can't be self-booked (no duration set)")
        end_at = start_at + timedelta(minutes=offering.duration_minutes)

        overlap = await self.session.execute(
            select(ScheduledEvent.id).where(
                ScheduledEvent.branch_id == branch.id,
                ScheduledEvent.status.in_([ScheduledEventStatus.PENDING, ScheduledEventStatus.CONFIRMED]),
                ScheduledEvent.start_at < end_at,
                ScheduledEvent.end_at > start_at,
            )
        )
        if overlap.scalar_one_or_none() is not None:
            raise ConflictError("This time slot was just taken — please pick another one")

        client = await self._find_or_create_client(branch, client_full_name, client_phone, client_email)

        return await ScheduledEventService(self.session).create(
            branch_id=branch.id,
            client_id=client.id,
            offering_id=offering.id,
            resource_id=None,
            start_at=start_at,
            end_at=end_at,
            status=ScheduledEventStatus.PENDING,
            recurrence_rule=None,
            notes=None,
            custom_attributes={"source": "public_booking"},
        )
