from datetime import date as date_type
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.catalog.models import Offering
from app.modules.organizations.models import Branch
from app.modules.scheduling.models import ScheduledEvent, ScheduledEventStatus

_WEEKDAY_KEYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


async def compute_available_slots(
    session: AsyncSession, branch: Branch, offering: Offering, target_date: date_type
) -> list[tuple[datetime, datetime]]:
    """Branch.working_hours is expected as {"mon": [["09:00", "18:00"]], ...}, in the
    branch's own timezone. Slots are sliced at the offering's duration and checked
    against existing bookings for the whole branch — this boilerplate doesn't do
    per-resource availability; a vertical that lets clients pick a specific staff member
    should also filter by resource_id here."""
    if offering.duration_minutes is None:
        return []

    tz = ZoneInfo(branch.timezone)
    weekday_key = _WEEKDAY_KEYS[target_date.weekday()]
    ranges = branch.working_hours.get(weekday_key, [])
    if not ranges:
        return []

    duration = timedelta(minutes=offering.duration_minutes)
    day_start = datetime.combine(target_date, time.min, tzinfo=tz)
    day_end = day_start + timedelta(days=1)

    result = await session.execute(
        select(ScheduledEvent).where(
            ScheduledEvent.branch_id == branch.id,
            ScheduledEvent.status.in_([ScheduledEventStatus.PENDING, ScheduledEventStatus.CONFIRMED]),
            ScheduledEvent.start_at < day_end,
            ScheduledEvent.end_at > day_start,
        )
    )
    booked = [(event.start_at, event.end_at) for event in result.scalars().all()]

    slots: list[tuple[datetime, datetime]] = []
    for start_str, end_str in ranges:
        range_start = datetime.combine(target_date, time.fromisoformat(start_str), tzinfo=tz)
        range_end = datetime.combine(target_date, time.fromisoformat(end_str), tzinfo=tz)
        cursor = range_start
        while cursor + duration <= range_end:
            slot_end = cursor + duration
            overlaps = any(
                cursor < booked_end and slot_end > booked_start for booked_start, booked_end in booked
            )
            if not overlaps:
                slots.append((cursor, slot_end))
            cursor += duration
    return slots
