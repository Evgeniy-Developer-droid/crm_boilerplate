import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.security import get_current_user, require_role
from app.modules.scheduling.schemas import (
    ResourceCreate,
    ResourceRead,
    ResourceUpdate,
    ScheduledEventCreate,
    ScheduledEventRead,
    ScheduledEventUpdate,
)
from app.modules.scheduling.service import ResourceService, ScheduledEventService
from app.modules.users.models import UserRole

resources_router = APIRouter(
    prefix="/resources", tags=["scheduling"], dependencies=[Depends(get_current_user)]
)
events_router = APIRouter(
    prefix="/scheduled-events", tags=["scheduling"], dependencies=[Depends(get_current_user)]
)


@resources_router.get("", response_model=list[ResourceRead])
async def list_resources(
    branch_id: uuid.UUID | None = None,
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
) -> list[ResourceRead]:
    return await ResourceService(db).list(branch_id=branch_id, limit=limit, offset=offset)  # type: ignore[return-value]


@resources_router.post(
    "",
    response_model=ResourceRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_role(UserRole.OWNER, UserRole.ADMIN, UserRole.MANAGER))],
)
async def create_resource(data: ResourceCreate, db: AsyncSession = Depends(get_db)) -> ResourceRead:
    return await ResourceService(db).create(**data.model_dump())  # type: ignore[return-value]


@resources_router.get("/{resource_id}", response_model=ResourceRead)
async def get_resource(resource_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> ResourceRead:
    return await ResourceService(db).get(resource_id)  # type: ignore[return-value]


@resources_router.patch(
    "/{resource_id}",
    response_model=ResourceRead,
    dependencies=[Depends(require_role(UserRole.OWNER, UserRole.ADMIN, UserRole.MANAGER))],
)
async def update_resource(
    resource_id: uuid.UUID, data: ResourceUpdate, db: AsyncSession = Depends(get_db)
) -> ResourceRead:
    return await ResourceService(db).update(resource_id, data.model_dump(exclude_unset=True))  # type: ignore[return-value]


@resources_router.delete(
    "/{resource_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_role(UserRole.OWNER, UserRole.ADMIN, UserRole.MANAGER))],
)
async def delete_resource(resource_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> None:
    await ResourceService(db).delete(resource_id)


@events_router.get("", response_model=list[ScheduledEventRead])
async def list_scheduled_events(
    branch_id: uuid.UUID | None = None,
    client_id: uuid.UUID | None = None,
    resource_id: uuid.UUID | None = None,
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
) -> list[ScheduledEventRead]:
    return await ScheduledEventService(db).list(  # type: ignore[return-value]
        branch_id=branch_id, client_id=client_id, resource_id=resource_id, limit=limit, offset=offset
    )


@events_router.post("", response_model=ScheduledEventRead, status_code=status.HTTP_201_CREATED)
async def create_scheduled_event(
    data: ScheduledEventCreate, db: AsyncSession = Depends(get_db)
) -> ScheduledEventRead:
    return await ScheduledEventService(db).create(**data.model_dump())  # type: ignore[return-value]


@events_router.get("/{event_id}", response_model=ScheduledEventRead)
async def get_scheduled_event(event_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> ScheduledEventRead:
    return await ScheduledEventService(db).get(event_id)  # type: ignore[return-value]


@events_router.patch("/{event_id}", response_model=ScheduledEventRead)
async def update_scheduled_event(
    event_id: uuid.UUID, data: ScheduledEventUpdate, db: AsyncSession = Depends(get_db)
) -> ScheduledEventRead:
    return await ScheduledEventService(db).update(event_id, data.model_dump(exclude_unset=True))  # type: ignore[return-value]


@events_router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_scheduled_event(event_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> None:
    await ScheduledEventService(db).delete(event_id)
