import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.security import get_current_user, require_role
from app.modules.notifications.schemas import (
    CommunicationLogRead,
    NotificationTemplateCreate,
    NotificationTemplateRead,
    NotificationTemplateUpdate,
)
from app.modules.notifications.service import CommunicationLogService, NotificationTemplateService
from app.modules.users.models import UserRole

templates_router = APIRouter(
    prefix="/notification-templates",
    tags=["notifications"],
    dependencies=[Depends(require_role(UserRole.OWNER, UserRole.ADMIN))],
)
logs_router = APIRouter(
    prefix="/communication-logs", tags=["notifications"], dependencies=[Depends(get_current_user)]
)


@templates_router.get("", response_model=list[NotificationTemplateRead])
async def list_notification_templates(
    organization_id: uuid.UUID | None = None,
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
) -> list[NotificationTemplateRead]:
    return await NotificationTemplateService(db).list(  # type: ignore[return-value]
        organization_id=organization_id, limit=limit, offset=offset
    )


@templates_router.post("", response_model=NotificationTemplateRead, status_code=status.HTTP_201_CREATED)
async def create_notification_template(
    data: NotificationTemplateCreate, db: AsyncSession = Depends(get_db)
) -> NotificationTemplateRead:
    return await NotificationTemplateService(db).create(**data.model_dump())  # type: ignore[return-value]


@templates_router.get("/{template_id}", response_model=NotificationTemplateRead)
async def get_notification_template(
    template_id: uuid.UUID, db: AsyncSession = Depends(get_db)
) -> NotificationTemplateRead:
    return await NotificationTemplateService(db).get(template_id)  # type: ignore[return-value]


@templates_router.patch("/{template_id}", response_model=NotificationTemplateRead)
async def update_notification_template(
    template_id: uuid.UUID, data: NotificationTemplateUpdate, db: AsyncSession = Depends(get_db)
) -> NotificationTemplateRead:
    return await NotificationTemplateService(db).update(  # type: ignore[return-value]
        template_id, data.model_dump(exclude_unset=True)
    )


@templates_router.delete("/{template_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_notification_template(template_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> None:
    await NotificationTemplateService(db).delete(template_id)


@logs_router.get("", response_model=list[CommunicationLogRead])
async def list_communication_logs(
    organization_id: uuid.UUID | None = None,
    related_entity_id: uuid.UUID | None = None,
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
) -> list[CommunicationLogRead]:
    return await CommunicationLogService(db).list(  # type: ignore[return-value]
        organization_id=organization_id, related_entity_id=related_entity_id, limit=limit, offset=offset
    )


@logs_router.get("/{log_id}", response_model=CommunicationLogRead)
async def get_communication_log(
    log_id: uuid.UUID, db: AsyncSession = Depends(get_db)
) -> CommunicationLogRead:
    return await CommunicationLogService(db).get(log_id)  # type: ignore[return-value]
