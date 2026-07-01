import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.security import get_current_user, require_role
from app.modules.clients.schemas import (
    ClientCreate,
    ClientRead,
    ClientUpdate,
    TagCreate,
    TagRead,
    TagUpdate,
)
from app.modules.clients.service import ClientService, TagService
from app.modules.users.models import UserRole

clients_router = APIRouter(
    prefix="/clients", tags=["clients"], dependencies=[Depends(get_current_user)]
)
tags_router = APIRouter(prefix="/tags", tags=["tags"], dependencies=[Depends(get_current_user)])


@clients_router.get("", response_model=list[ClientRead])
async def list_clients(
    branch_id: uuid.UUID | None = None,
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
) -> list[ClientRead]:
    return await ClientService(db).list(branch_id=branch_id, limit=limit, offset=offset)  # type: ignore[return-value]


@clients_router.post("", response_model=ClientRead, status_code=status.HTTP_201_CREATED)
async def create_client(data: ClientCreate, db: AsyncSession = Depends(get_db)) -> ClientRead:
    return await ClientService(db).create(**data.model_dump())  # type: ignore[return-value]


@clients_router.get("/{client_id}", response_model=ClientRead)
async def get_client(client_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> ClientRead:
    return await ClientService(db).get(client_id)  # type: ignore[return-value]


@clients_router.patch("/{client_id}", response_model=ClientRead)
async def update_client(
    client_id: uuid.UUID, data: ClientUpdate, db: AsyncSession = Depends(get_db)
) -> ClientRead:
    return await ClientService(db).update(client_id, data.model_dump(exclude_unset=True))  # type: ignore[return-value]


@clients_router.delete(
    "/{client_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_role(UserRole.OWNER, UserRole.ADMIN))],
)
async def delete_client(client_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> None:
    await ClientService(db).delete(client_id)


@tags_router.get("", response_model=list[TagRead])
async def list_tags(
    organization_id: uuid.UUID | None = None,
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
) -> list[TagRead]:
    return await TagService(db).list(organization_id=organization_id, limit=limit, offset=offset)  # type: ignore[return-value]


@tags_router.post(
    "",
    response_model=TagRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_role(UserRole.OWNER, UserRole.ADMIN, UserRole.MANAGER))],
)
async def create_tag(data: TagCreate, db: AsyncSession = Depends(get_db)) -> TagRead:
    return await TagService(db).create(**data.model_dump())  # type: ignore[return-value]


@tags_router.patch(
    "/{tag_id}",
    response_model=TagRead,
    dependencies=[Depends(require_role(UserRole.OWNER, UserRole.ADMIN, UserRole.MANAGER))],
)
async def update_tag(tag_id: uuid.UUID, data: TagUpdate, db: AsyncSession = Depends(get_db)) -> TagRead:
    return await TagService(db).update(tag_id, data.model_dump(exclude_unset=True))  # type: ignore[return-value]


@tags_router.delete(
    "/{tag_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_role(UserRole.OWNER, UserRole.ADMIN, UserRole.MANAGER))],
)
async def delete_tag(tag_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> None:
    await TagService(db).delete(tag_id)
