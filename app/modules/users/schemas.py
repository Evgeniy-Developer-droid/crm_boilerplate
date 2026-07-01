import uuid

from pydantic import BaseModel, EmailStr, Field

from app.core.schemas import TimestampedReadSchema
from app.modules.users.models import UserRole


class UserBase(BaseModel):
    email: EmailStr
    role: UserRole
    display_name: str
    is_active: bool = True


class UserCreate(UserBase):
    password: str = Field(min_length=8)
    branch_ids: list[uuid.UUID] = Field(default_factory=list)


class UserUpdate(BaseModel):
    email: EmailStr | None = None
    role: UserRole | None = None
    display_name: str | None = None
    is_active: bool | None = None
    password: str | None = Field(default=None, min_length=8)
    branch_ids: list[uuid.UUID] | None = None


class UserRead(UserBase, TimestampedReadSchema):
    pass


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str


class AccessToken(BaseModel):
    access_token: str
    token_type: str = "bearer"
