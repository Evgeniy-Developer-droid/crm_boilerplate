import uuid
from typing import Any

from sqlalchemy import select

from app.core.service import CRUDService
from app.modules.clients.models import Client, Tag
from app.modules.clients.repository import ClientRepository, TagRepository


class TagService(CRUDService[Tag]):
    repository_cls = TagRepository
    not_found_message = "Tag not found"


class ClientService(CRUDService[Client]):
    repository_cls = ClientRepository
    not_found_message = "Client not found"

    async def _resolve_tags(self, tag_ids: list[uuid.UUID]) -> list[Tag]:
        if not tag_ids:
            return []
        result = await self.session.execute(select(Tag).where(Tag.id.in_(tag_ids)))
        return list(result.scalars().all())

    async def create(self, **data: Any) -> Client:
        tag_ids = data.pop("tag_ids", [])
        client = await self.repo.create(**data)
        # The `tags` collection must be loaded before assignment — otherwise SQLAlchemy's
        # attribute-set diffing tries to lazy-load the old value, which isn't allowed
        # mid-request on an AsyncSession (raises MissingGreenlet).
        await self.session.refresh(client, attribute_names=["tags"])
        client.tags = await self._resolve_tags(tag_ids)
        await self.session.flush()
        await self.session.refresh(client)
        return client

    async def update(self, id: uuid.UUID, data: dict[str, Any]) -> Client:
        tag_ids = data.pop("tag_ids", None)
        client = await self.get(id)
        client = await self.repo.update(client, data)
        if tag_ids is not None:
            await self.session.refresh(client, attribute_names=["tags"])
            client.tags = await self._resolve_tags(tag_ids)
            await self.session.flush()
            await self.session.refresh(client)
        return client
