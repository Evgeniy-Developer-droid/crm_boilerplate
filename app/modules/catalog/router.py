import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.security import get_current_user, require_role
from app.modules.catalog.schemas import OfferingCreate, OfferingRead, OfferingUpdate
from app.modules.catalog.service import OfferingService
from app.modules.users.models import UserRole

router = APIRouter(prefix="/offerings", tags=["catalog"], dependencies=[Depends(get_current_user)])


@router.get("", response_model=list[OfferingRead])
async def list_offerings(
    branch_id: uuid.UUID | None = None,
    status_filter: str | None = None,
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
) -> list[OfferingRead]:
    return await OfferingService(db).list(  # type: ignore[return-value]
        branch_id=branch_id, status=status_filter, limit=limit, offset=offset
    )


@router.post(
    "",
    response_model=OfferingRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_role(UserRole.OWNER, UserRole.ADMIN, UserRole.MANAGER))],
)
async def create_offering(data: OfferingCreate, db: AsyncSession = Depends(get_db)) -> OfferingRead:
    return await OfferingService(db).create(**data.model_dump())  # type: ignore[return-value]


@router.get("/{offering_id}", response_model=OfferingRead)
async def get_offering(offering_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> OfferingRead:
    return await OfferingService(db).get(offering_id)  # type: ignore[return-value]


@router.patch(
    "/{offering_id}",
    response_model=OfferingRead,
    dependencies=[Depends(require_role(UserRole.OWNER, UserRole.ADMIN, UserRole.MANAGER))],
)
async def update_offering(
    offering_id: uuid.UUID, data: OfferingUpdate, db: AsyncSession = Depends(get_db)
) -> OfferingRead:
    return await OfferingService(db).update(offering_id, data.model_dump(exclude_unset=True))  # type: ignore[return-value]


@router.delete(
    "/{offering_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_role(UserRole.OWNER, UserRole.ADMIN, UserRole.MANAGER))],
)
async def delete_offering(offering_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> None:
    await OfferingService(db).delete(offering_id)
