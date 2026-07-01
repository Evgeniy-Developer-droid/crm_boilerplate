import logging
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.clients.models import Client
from app.modules.notifications.channels import CHANNEL_REGISTRY
from app.modules.notifications.models import (
    CommunicationLog,
    CommunicationStatus,
    NotificationChannelType,
    NotificationEventType,
    NotificationTemplate,
)
from app.modules.organizations.models import Branch, Organization
from app.modules.scheduling.models import ScheduledEvent, ScheduledEventStatus
from app.workers.celery_app import celery_app
from app.workers.db import run_async, task_session

logger = logging.getLogger("workers.tasks")

# How often the beat schedule below actually fires (see celery_app.conf.beat_schedule).
# The dispatch window has to match the tick so events aren't skipped or double-sent.
_BEAT_TICK_MINUTES = 10


def _pick_channel(client: Client) -> tuple[NotificationChannelType, str | None]:
    if client.phone:
        return NotificationChannelType.SMS, client.phone
    if client.email:
        return NotificationChannelType.EMAIL, client.email
    return NotificationChannelType.EMAIL, None


async def _find_template(
    session: AsyncSession,
    organization: Organization,
    channel: NotificationChannelType,
    event_type: NotificationEventType,
    language: str,
) -> NotificationTemplate | None:
    for candidate_language in dict.fromkeys([language, organization.default_language]):
        result = await session.execute(
            select(NotificationTemplate).where(
                NotificationTemplate.organization_id == organization.id,
                NotificationTemplate.channel == channel,
                NotificationTemplate.event_type == event_type,
                NotificationTemplate.language == candidate_language,
            )
        )
        template = result.scalar_one_or_none()
        if template is not None:
            return template
    return None


async def _already_notified(
    session: AsyncSession, event_id: uuid.UUID, event_type: NotificationEventType
) -> bool:
    result = await session.execute(
        select(CommunicationLog.id).where(
            CommunicationLog.related_entity_type == "scheduled_event",
            CommunicationLog.related_entity_id == event_id,
            CommunicationLog.event_type == event_type,
        )
    )
    return result.scalar_one_or_none() is not None


async def _send_reminder(
    session: AsyncSession, event: ScheduledEvent, event_type: NotificationEventType
) -> None:
    if await _already_notified(session, event.id, event_type):
        return

    client = await session.get(Client, event.client_id)
    branch = await session.get(Branch, event.branch_id)
    if client is None or branch is None:
        return
    organization = await session.get(Organization, branch.organization_id)
    if organization is None:
        return

    channel_type, recipient = _pick_channel(client)
    if recipient is None:
        return

    language = client.preferred_language or organization.default_language
    template = await _find_template(session, organization, channel_type, event_type, language)
    if template is None:
        logger.info(
            "No %s/%s/%s notification template for org %s — skipping reminder for event %s",
            channel_type.value,
            event_type.value,
            language,
            organization.id,
            event.id,
        )
        return

    body = template.body_template.format(
        client_name=client.full_name,
        branch_name=branch.name,
        start_at=event.start_at.isoformat(),
    )

    log = CommunicationLog(
        organization_id=organization.id,
        channel=channel_type,
        event_type=event_type,
        recipient=recipient,
        body=body,
        related_entity_type="scheduled_event",
        related_entity_id=event.id,
        status=CommunicationStatus.PENDING,
    )
    session.add(log)
    await session.flush()

    success = await CHANNEL_REGISTRY[channel_type].send(recipient, body)
    log.status = CommunicationStatus.SENT if success else CommunicationStatus.FAILED
    log.sent_at = datetime.now(UTC) if success else None


async def _dispatch_reminders(hours_before: int, event_type: NotificationEventType) -> None:
    async with task_session() as session:
        window_start = datetime.now(UTC) + timedelta(hours=hours_before)
        window_end = window_start + timedelta(minutes=_BEAT_TICK_MINUTES)
        result = await session.execute(
            select(ScheduledEvent).where(
                ScheduledEvent.start_at >= window_start,
                ScheduledEvent.start_at < window_end,
                ScheduledEvent.status.in_([ScheduledEventStatus.PENDING, ScheduledEventStatus.CONFIRMED]),
            )
        )
        events = result.scalars().all()
        for event in events:
            await _send_reminder(session, event, event_type)
        await session.commit()


@celery_app.task(name="notifications.dispatch_reminders_24h")
def dispatch_reminders_24h_task() -> None:
    run_async(lambda: _dispatch_reminders(24, NotificationEventType.REMINDER_24H))


@celery_app.task(name="notifications.dispatch_reminders_1h")
def dispatch_reminders_1h_task() -> None:
    run_async(lambda: _dispatch_reminders(1, NotificationEventType.REMINDER_1H))
