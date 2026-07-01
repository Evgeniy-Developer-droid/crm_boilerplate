import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.security import get_current_user, require_role
from app.modules.users.models import UserRole
from app.verticals.example.schemas import (
    BarbershopServiceDetailsCreate,
    BarbershopServiceDetailsRead,
    BarbershopServiceDetailsUpdate,
)
from app.verticals.example.service import BarbershopServiceDetailsService

router = APIRouter(
    prefix="/vertical-example/barbershop-service-details",
    tags=["vertical-example"],
    dependencies=[Depends(get_current_user)],
)

_WRITE_ROLES = [Depends(require_role(UserRole.OWNER, UserRole.ADMIN, UserRole.MANAGER))]


@router.get("", response_model=list[BarbershopServiceDetailsRead])
async def list_details(
    offering_id: uuid.UUID | None = None,
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
) -> list[BarbershopServiceDetailsRead]:
    return await BarbershopServiceDetailsService(db).list(  # type: ignore[return-value]
        offering_id=offering_id, limit=limit, offset=offset
    )


@router.post(
    "",
    response_model=BarbershopServiceDetailsRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=_WRITE_ROLES,
)
async def create_details(
    data: BarbershopServiceDetailsCreate, db: AsyncSession = Depends(get_db)
) -> BarbershopServiceDetailsRead:
    return await BarbershopServiceDetailsService(db).create(**data.model_dump())  # type: ignore[return-value]


@router.get("/{details_id}", response_model=BarbershopServiceDetailsRead)
async def get_details(
    details_id: uuid.UUID, db: AsyncSession = Depends(get_db)
) -> BarbershopServiceDetailsRead:
    return await BarbershopServiceDetailsService(db).get(details_id)  # type: ignore[return-value]


@router.patch("/{details_id}", response_model=BarbershopServiceDetailsRead, dependencies=_WRITE_ROLES)
async def update_details(
    details_id: uuid.UUID, data: BarbershopServiceDetailsUpdate, db: AsyncSession = Depends(get_db)
) -> BarbershopServiceDetailsRead:
    return await BarbershopServiceDetailsService(db).update(  # type: ignore[return-value]
        details_id, data.model_dump(exclude_unset=True)
    )


@router.delete("/{details_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=_WRITE_ROLES)
async def delete_details(details_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> None:
    await BarbershopServiceDetailsService(db).delete(details_id)
