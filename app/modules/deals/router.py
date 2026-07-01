import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.security import get_current_user
from app.modules.deals.schemas import DealCreate, DealRead, DealUpdate
from app.modules.deals.service import DealService

router = APIRouter(prefix="/deals", tags=["deals"], dependencies=[Depends(get_current_user)])


@router.get("", response_model=list[DealRead])
async def list_deals(
    client_id: uuid.UUID | None = None,
    assigned_to_user_id: uuid.UUID | None = None,
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
) -> list[DealRead]:
    return await DealService(db).list(  # type: ignore[return-value]
        client_id=client_id, assigned_to_user_id=assigned_to_user_id, limit=limit, offset=offset
    )


@router.post("", response_model=DealRead, status_code=status.HTTP_201_CREATED)
async def create_deal(data: DealCreate, db: AsyncSession = Depends(get_db)) -> DealRead:
    return await DealService(db).create(**data.model_dump())  # type: ignore[return-value]


@router.get("/{deal_id}", response_model=DealRead)
async def get_deal(deal_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> DealRead:
    return await DealService(db).get(deal_id)  # type: ignore[return-value]


@router.patch("/{deal_id}", response_model=DealRead)
async def update_deal(deal_id: uuid.UUID, data: DealUpdate, db: AsyncSession = Depends(get_db)) -> DealRead:
    return await DealService(db).update(deal_id, data.model_dump(exclude_unset=True))  # type: ignore[return-value]


@router.delete("/{deal_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_deal(deal_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> None:
    await DealService(db).delete(deal_id)
