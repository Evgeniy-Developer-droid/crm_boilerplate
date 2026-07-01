from typing import Any, Generic, TypeVar
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.core.repository import BaseRepository

ModelType = TypeVar("ModelType")


class CRUDService(Generic[ModelType]):
    """Generic CRUD service on top of BaseRepository. Subclass and set `repository_cls`.

    Override create/update in subclasses that need extra logic (e.g. password hashing,
    many-to-many relations) instead of bypassing this base.
    """

    repository_cls: type[BaseRepository]
    not_found_message: str = "Not found"

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repo = self.repository_cls(session)

    async def list(self, *, limit: int = 50, offset: int = 0, **filters: Any) -> list[ModelType]:
        return await self.repo.list(limit=limit, offset=offset, **filters)

    async def get(self, id: UUID) -> ModelType:
        obj = await self.repo.get(id)
        if obj is None:
            raise NotFoundError(self.not_found_message)
        return obj

    async def create(self, **data: Any) -> ModelType:
        return await self.repo.create(**data)

    async def update(self, id: UUID, data: dict[str, Any]) -> ModelType:
        obj = await self.get(id)
        return await self.repo.update(obj, data)

    async def delete(self, id: UUID) -> None:
        obj = await self.get(id)
        await self.repo.delete(obj)
