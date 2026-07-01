import uuid

from pydantic import BaseModel, Field

from app.core.schemas import TimestampedReadSchema
from app.modules.organizations.models import VerticalType


class OrganizationBase(BaseModel):
    name: str
    vertical_type: VerticalType
    country: str = Field(min_length=2, max_length=2)
    default_language: str = Field(default="en", min_length=2, max_length=5)
    timezone: str = "UTC"
    branding: dict = Field(default_factory=dict)
    settings: dict = Field(default_factory=dict)


class OrganizationCreate(OrganizationBase):
    pass


class OrganizationUpdate(BaseModel):
    name: str | None = None
    vertical_type: VerticalType | None = None
    country: str | None = Field(default=None, min_length=2, max_length=2)
    default_language: str | None = Field(default=None, min_length=2, max_length=5)
    timezone: str | None = None
    branding: dict | None = None
    settings: dict | None = None


class OrganizationRead(OrganizationBase, TimestampedReadSchema):
    pass


_SLUG_PATTERN = r"^[a-z0-9]+(-[a-z0-9]+)*$"


class BranchBase(BaseModel):
    organization_id: uuid.UUID
    name: str
    slug: str = Field(min_length=2, max_length=100, pattern=_SLUG_PATTERN)
    address: str | None = None
    country: str | None = Field(default=None, min_length=2, max_length=2)
    timezone: str = "UTC"
    working_hours: dict = Field(default_factory=dict)
    contact_phone: str | None = None


class BranchCreate(BranchBase):
    pass


class BranchUpdate(BaseModel):
    name: str | None = None
    slug: str | None = Field(default=None, min_length=2, max_length=100, pattern=_SLUG_PATTERN)
    address: str | None = None
    country: str | None = Field(default=None, min_length=2, max_length=2)
    timezone: str | None = None
    working_hours: dict | None = None
    contact_phone: str | None = None


class BranchRead(BranchBase, TimestampedReadSchema):
    pass
