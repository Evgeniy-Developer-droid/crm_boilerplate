import uuid
from typing import Any

from sqlalchemy import select

from app.core.security import hash_password
from app.core.service import CRUDService
from app.modules.organizations.models import Branch
from app.modules.users.models import User
from app.modules.users.repository import UserRepository


class UserService(CRUDService[User]):
    repository_cls = UserRepository
    not_found_message = "User not found"

    async def _resolve_branches(self, branch_ids: list[uuid.UUID]) -> list[Branch]:
        if not branch_ids:
            return []
        result = await self.session.execute(select(Branch).where(Branch.id.in_(branch_ids)))
        return list(result.scalars().all())

    async def create(self, **data: Any) -> User:
        branch_ids = data.pop("branch_ids", [])
        password = data.pop("password")
        data["password_hash"] = hash_password(password)
        user = await self.repo.create(**data)
        # The `branches` collection must be loaded before assignment — otherwise
        # SQLAlchemy's attribute-set diffing tries to lazy-load the old value, which
        # isn't allowed mid-request on an AsyncSession (raises MissingGreenlet).
        await self.session.refresh(user, attribute_names=["branches"])
        user.branches = await self._resolve_branches(branch_ids)
        await self.session.flush()
        await self.session.refresh(user)
        return user

    async def update(self, id: uuid.UUID, data: dict[str, Any]) -> User:
        branch_ids = data.pop("branch_ids", None)
        password = data.pop("password", None)
        if password:
            data["password_hash"] = hash_password(password)
        user = await self.get(id)
        user = await self.repo.update(user, data)
        if branch_ids is not None:
            await self.session.refresh(user, attribute_names=["branches"])
            user.branches = await self._resolve_branches(branch_ids)
            await self.session.flush()
            await self.session.refresh(user)
        return user

    async def get_by_email(self, email: str) -> User | None:
        result = await self.session.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()
