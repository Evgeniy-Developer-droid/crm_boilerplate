import enum
import uuid

from sqlalchemy import Enum as SAEnum
from sqlalchemy import ForeignKey, Numeric, String
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.base import Base, CustomAttributesMixin, TimestampMixin, UUIDMixin
from app.modules.organizations.models import Branch


class OfferingStatus(str, enum.Enum):
    ACTIVE = "active"
    ARCHIVED = "archived"


class Offering(UUIDMixin, TimestampMixin, CustomAttributesMixin, Base):
    """Abstract sellable thing: a service, a course/lesson, or a property listing.

    Vertical-specific data (e.g. PropertyListingDetails) hangs off this via a 1:1 FK
    in the vertical's own module, rather than widening this table.
    """

    __tablename__ = "offerings"

    branch_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("branches.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(String(2000))
    category: Mapped[str | None] = mapped_column(String(100))
    price: Mapped[float | None] = mapped_column(Numeric(12, 2))
    duration_minutes: Mapped[int | None] = mapped_column()
    status: Mapped[OfferingStatus] = mapped_column(
        SAEnum(OfferingStatus, name="offering_status", native_enum=False),
        nullable=False,
        default=OfferingStatus.ACTIVE,
    )

    branch: Mapped["Branch"] = relationship()
