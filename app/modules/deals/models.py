import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Numeric, String
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.base import Base, TimestampMixin, UUIDMixin
from app.modules.clients.models import Client
from app.modules.users.models import User


class DealStatus(str, enum.Enum):
    OPEN = "open"
    WON = "won"
    LOST = "lost"


class Deal(UUIDMixin, TimestampMixin, Base):
    """CRM pipeline opportunity, for verticals with a longer sales cycle
    (real estate transactions, lesson-package upsells)."""

    __tablename__ = "deals"

    client_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("clients.id", ondelete="CASCADE"), nullable=False
    )
    pipeline_stage: Mapped[str] = mapped_column(String(100), nullable=False)
    value: Mapped[float | None] = mapped_column(Numeric(12, 2))
    assigned_to_user_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    expected_close_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[DealStatus] = mapped_column(
        SAEnum(DealStatus, name="deal_status", native_enum=False), nullable=False, default=DealStatus.OPEN
    )

    client: Mapped["Client"] = relationship()
    assigned_to: Mapped["User | None"] = relationship()
