import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.security import require_role
from app.modules.organizations.schemas import (
    BranchCreate,
    BranchRead,
    BranchUpdate,
    OrganizationCreate,
    OrganizationRead,
    OrganizationUpdate,
)
from app.modules.organizations.service import BranchService, OrganizationService
from app.modules.users.models import UserRole

organizations_router = APIRouter(prefix="/organizations", tags=["organizations"])
branches_router = APIRouter(prefix="/branches", tags=["branches"])


@organizations_router.get("", response_model=list[OrganizationRead])
async def list_organizations(
    limit: int = 50, offset: int = 0, db: AsyncSession = Depends(get_db)
) -> list[OrganizationRead]:
    return await OrganizationService(db).list(limit=limit, offset=offset)  # type: ignore[return-value]


@organizations_router.post(
    "",
    response_model=OrganizationRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_role(UserRole.OWNER))],
)
async def create_organization(
    data: OrganizationCreate, db: AsyncSession = Depends(get_db)
) -> OrganizationRead:
    return await OrganizationService(db).create(**data.model_dump())  # type: ignore[return-value]


@organizations_router.get("/{organization_id}", response_model=OrganizationRead)
async def get_organization(
    organization_id: uuid.UUID, db: AsyncSession = Depends(get_db)
) -> OrganizationRead:
    return await OrganizationService(db).get(organization_id)  # type: ignore[return-value]


@organizations_router.patch(
    "/{organization_id}",
    response_model=OrganizationRead,
    dependencies=[Depends(require_role(UserRole.OWNER))],
)
async def update_organization(
    organization_id: uuid.UUID, data: OrganizationUpdate, db: AsyncSession = Depends(get_db)
) -> OrganizationRead:
    return await OrganizationService(db).update(  # type: ignore[return-value]
        organization_id, data.model_dump(exclude_unset=True)
    )


@organizations_router.delete(
    "/{organization_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_role(UserRole.OWNER))],
)
async def delete_organization(organization_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> None:
    await OrganizationService(db).delete(organization_id)


@branches_router.get("", response_model=list[BranchRead])
async def list_branches(
    organization_id: uuid.UUID | None = None,
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
) -> list[BranchRead]:
    return await BranchService(db).list(  # type: ignore[return-value]
        organization_id=organization_id, limit=limit, offset=offset
    )


@branches_router.post(
    "",
    response_model=BranchRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_role(UserRole.OWNER, UserRole.ADMIN))],
)
async def create_branch(data: BranchCreate, db: AsyncSession = Depends(get_db)) -> BranchRead:
    return await BranchService(db).create(**data.model_dump())  # type: ignore[return-value]


@branches_router.get("/{branch_id}", response_model=BranchRead)
async def get_branch(branch_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> BranchRead:
    return await BranchService(db).get(branch_id)  # type: ignore[return-value]


@branches_router.patch(
    "/{branch_id}",
    response_model=BranchRead,
    dependencies=[Depends(require_role(UserRole.OWNER, UserRole.ADMIN))],
)
async def update_branch(
    branch_id: uuid.UUID, data: BranchUpdate, db: AsyncSession = Depends(get_db)
) -> BranchRead:
    return await BranchService(db).update(  # type: ignore[return-value]
        branch_id, data.model_dump(exclude_unset=True)
    )


@branches_router.delete(
    "/{branch_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_role(UserRole.OWNER, UserRole.ADMIN))],
)
async def delete_branch(branch_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> None:
    await BranchService(db).delete(branch_id)
