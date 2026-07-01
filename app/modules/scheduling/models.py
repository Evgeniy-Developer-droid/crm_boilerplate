import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.base import Base, CustomAttributesMixin, TimestampMixin, UUIDMixin
from app.modules.catalog.models import Offering
from app.modules.clients.models import Client
from app.modules.organizations.models import Branch


class ResourceType(str, enum.Enum):
    STAFF = "staff"
    ROOM = "room"
    EQUIPMENT = "equipment"
    TEAM = "team"


class ScheduledEventStatus(str, enum.Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    NO_SHOW = "no_show"


class Resource(UUIDMixin, TimestampMixin, Base):
    """The thing/person booked to fulfil a ScheduledEvent: usually a staff member,
    sometimes a room/equipment/team."""

    __tablename__ = "resources"

    branch_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("branches.id", ondelete="CASCADE"), nullable=False
    )
    resource_type: Mapped[ResourceType] = mapped_column(
        SAEnum(ResourceType, name="resource_type", native_enum=False), nullable=False
    )
    linked_user_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)

    branch: Mapped["Branch"] = relationship()


class ScheduledEvent(UUIDMixin, TimestampMixin, CustomAttributesMixin, Base):
    """Abstract booking: an appointment, a cleaning job, a lesson, a property viewing."""

    __tablename__ = "scheduled_events"

    branch_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("branches.id", ondelete="CASCADE"), nullable=False
    )
    client_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("clients.id", ondelete="CASCADE"), nullable=False
    )
    offering_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("offerings.id", ondelete="CASCADE"), nullable=False
    )
    resource_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("resources.id", ondelete="SET NULL")
    )
    start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[ScheduledEventStatus] = mapped_column(
        SAEnum(ScheduledEventStatus, name="scheduled_event_status", native_enum=False),
        nullable=False,
        default=ScheduledEventStatus.PENDING,
    )
    recurrence_rule: Mapped[str | None] = mapped_column(String(500))
    notes: Mapped[str | None] = mapped_column(String(2000))

    branch: Mapped["Branch"] = relationship()
    client: Mapped["Client"] = relationship()
    offering: Mapped["Offering"] = relationship()
    resource: Mapped["Resource | None"] = relationship()
