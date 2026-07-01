import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    get_current_user,
    require_role,
    verify_password,
)
from app.modules.users.models import User, UserRole
from app.modules.users.schemas import (
    AccessToken,
    LoginRequest,
    RefreshRequest,
    TokenPair,
    UserCreate,
    UserRead,
    UserUpdate,
)
from app.modules.users.service import UserService

auth_router = APIRouter(prefix="/auth", tags=["auth"])
users_router = APIRouter(prefix="/users", tags=["users"])


@auth_router.post("/login", response_model=TokenPair)
async def login(data: LoginRequest, db: AsyncSession = Depends(get_db)) -> TokenPair:
    user = await UserService(db).get_by_email(data.email)
    if user is None or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User is inactive")
    return TokenPair(access_token=create_access_token(user.id), refresh_token=create_refresh_token(user.id))


@auth_router.post("/refresh", response_model=AccessToken)
async def refresh(data: RefreshRequest, db: AsyncSession = Depends(get_db)) -> AccessToken:
    user_id = decode_token(data.refresh_token, "refresh")
    user = await db.get(User, user_id)
    if user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found or inactive")
    return AccessToken(access_token=create_access_token(user.id))


@auth_router.get("/me", response_model=UserRead)
async def me(current_user: User = Depends(get_current_user)) -> UserRead:
    return current_user  # type: ignore[return-value]


@users_router.get(
    "", response_model=list[UserRead], dependencies=[Depends(require_role(UserRole.OWNER, UserRole.ADMIN))]
)
async def list_users(limit: int = 50, offset: int = 0, db: AsyncSession = Depends(get_db)) -> list[UserRead]:
    return await UserService(db).list(limit=limit, offset=offset)  # type: ignore[return-value]


@users_router.post(
    "",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_role(UserRole.OWNER, UserRole.ADMIN))],
)
async def create_user(data: UserCreate, db: AsyncSession = Depends(get_db)) -> UserRead:
    return await UserService(db).create(**data.model_dump())  # type: ignore[return-value]


@users_router.get(
    "/{user_id}",
    response_model=UserRead,
    dependencies=[Depends(require_role(UserRole.OWNER, UserRole.ADMIN))],
)
async def get_user(user_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> UserRead:
    return await UserService(db).get(user_id)  # type: ignore[return-value]


@users_router.patch(
    "/{user_id}",
    response_model=UserRead,
    dependencies=[Depends(require_role(UserRole.OWNER, UserRole.ADMIN))],
)
async def update_user(user_id: uuid.UUID, data: UserUpdate, db: AsyncSession = Depends(get_db)) -> UserRead:
    return await UserService(db).update(user_id, data.model_dump(exclude_unset=True))  # type: ignore[return-value]


@users_router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_role(UserRole.OWNER))],
)
async def delete_user(user_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> None:
    await UserService(db).delete(user_id)
