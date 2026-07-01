import enum
import uuid

from sqlalchemy import Enum as SAEnum
from sqlalchemy import ForeignKey, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.base import Base, TimestampMixin, UUIDMixin


class VerticalType(str, enum.Enum):
    BARBERSHOP = "barbershop"
    CLEANING = "cleaning"
    TUTORING = "tutoring"
    REAL_ESTATE = "real_estate"


class Organization(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "organizations"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    vertical_type: Mapped[VerticalType] = mapped_column(
        SAEnum(VerticalType, name="vertical_type", native_enum=False), nullable=False
    )
    country: Mapped[str] = mapped_column(String(2), nullable=False)
    default_language: Mapped[str] = mapped_column(String(5), nullable=False, default="en")
    timezone: Mapped[str] = mapped_column(String(64), nullable=False, default="UTC")
    branding: Mapped[dict] = mapped_column(JSONB, default=dict, server_default="{}")
    settings: Mapped[dict] = mapped_column(JSONB, default=dict, server_default="{}")

    branches: Mapped[list["Branch"]] = relationship(
        back_populates="organization", cascade="all, delete-orphan"
    )


class Branch(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "branches"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), nullable=False, unique=True, index=True)
    address: Mapped[str | None] = mapped_column(String(500))
    country: Mapped[str | None] = mapped_column(String(2))
    timezone: Mapped[str] = mapped_column(String(64), nullable=False, default="UTC")
    working_hours: Mapped[dict] = mapped_column(JSONB, default=dict, server_default="{}")
    contact_phone: Mapped[str | None] = mapped_column(String(32))

    organization: Mapped["Organization"] = relationship(back_populates="branches")
