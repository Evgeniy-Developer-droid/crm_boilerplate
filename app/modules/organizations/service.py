from sqlalchemy import select

from app.core.exceptions import NotFoundError
from app.core.service import CRUDService
from app.modules.organizations.models import Branch, Organization
from app.modules.organizations.repository import BranchRepository, OrganizationRepository


class OrganizationService(CRUDService[Organization]):
    repository_cls = OrganizationRepository
    not_found_message = "Organization not found"


class BranchService(CRUDService[Branch]):
    repository_cls = BranchRepository
    not_found_message = "Branch not found"

    async def get_by_slug(self, slug: str) -> Branch:
        result = await self.session.execute(select(Branch).where(Branch.slug == slug))
        branch = result.scalar_one_or_none()
        if branch is None:
            raise NotFoundError(self.not_found_message)
        return branch
