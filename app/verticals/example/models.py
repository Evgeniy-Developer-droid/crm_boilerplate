import uuid

from sqlalchemy import ForeignKey
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.base import Base, TimestampMixin, UUIDMixin
from app.modules.catalog.models import Offering


class BarbershopServiceDetails(UUIDMixin, TimestampMixin, Base):
    """Example vertical extension: a 1:1 detail row hanging off the core `Offering`
    table, instead of widening `offerings` with barbershop-only columns (see
    ARCHITECTURE.md section 6). When forking for a real vertical, delete this whole
    `app/verticals/example` package and add your own detail model(s) the same way."""

    __tablename__ = "barbershop_service_details"

    offering_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("offerings.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    requires_consultation: Mapped[bool] = mapped_column(default=False)
    skill_tags: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")

    offering: Mapped["Offering"] = relationship()
