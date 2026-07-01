import uuid

from sqlalchemy import Column, ForeignKey, String, Table
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.base import Base, CustomAttributesMixin, TimestampMixin, UUIDMixin
from app.modules.organizations.models import Branch

client_tags = Table(
    "client_tags",
    Base.metadata,
    Column(
        "client_id", PG_UUID(as_uuid=True), ForeignKey("clients.id", ondelete="CASCADE"), primary_key=True
    ),
    Column("tag_id", PG_UUID(as_uuid=True), ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True),
)


class Tag(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "tags"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)


class Client(UUIDMixin, TimestampMixin, CustomAttributesMixin, Base):
    __tablename__ = "clients"

    branch_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("branches.id", ondelete="CASCADE"), nullable=False
    )
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(32))
    email: Mapped[str | None] = mapped_column(String(255))
    source: Mapped[str | None] = mapped_column(String(100))
    preferred_language: Mapped[str | None] = mapped_column(String(5))

    branch: Mapped["Branch"] = relationship()
    tags: Mapped[list["Tag"]] = relationship(secondary=client_tags)
