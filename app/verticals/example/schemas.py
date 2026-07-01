import uuid

from pydantic import BaseModel, Field

from app.core.schemas import TimestampedReadSchema


class BarbershopServiceDetailsBase(BaseModel):
    offering_id: uuid.UUID
    requires_consultation: bool = False
    skill_tags: list[str] = Field(default_factory=list)


class BarbershopServiceDetailsCreate(BarbershopServiceDetailsBase):
    pass


class BarbershopServiceDetailsUpdate(BaseModel):
    requires_consultation: bool | None = None
    skill_tags: list[str] | None = None


class BarbershopServiceDetailsRead(BarbershopServiceDetailsBase, TimestampedReadSchema):
    pass
