import uuid

from pydantic import BaseModel, Field

from app.core.schemas import TimestampedReadSchema


class TagBase(BaseModel):
    organization_id: uuid.UUID
    name: str


class TagCreate(TagBase):
    pass


class TagUpdate(BaseModel):
    name: str | None = None


class TagRead(TagBase, TimestampedReadSchema):
    pass


class ClientBase(BaseModel):
    branch_id: uuid.UUID
    full_name: str
    phone: str | None = None
    email: str | None = None
    source: str | None = None
    preferred_language: str | None = Field(default=None, min_length=2, max_length=5)
    custom_attributes: dict = Field(default_factory=dict)


class ClientCreate(ClientBase):
    tag_ids: list[uuid.UUID] = Field(default_factory=list)


class ClientUpdate(BaseModel):
    branch_id: uuid.UUID | None = None
    full_name: str | None = None
    phone: str | None = None
    email: str | None = None
    source: str | None = None
    preferred_language: str | None = Field(default=None, min_length=2, max_length=5)
    custom_attributes: dict | None = None
    tag_ids: list[uuid.UUID] | None = None


class ClientRead(ClientBase, TimestampedReadSchema):
    pass
