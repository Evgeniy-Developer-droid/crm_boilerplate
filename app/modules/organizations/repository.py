from app.core.repository import BaseRepository
from app.modules.organizations.models import Branch, Organization


class OrganizationRepository(BaseRepository[Organization]):
    model = Organization


class BranchRepository(BaseRepository[Branch]):
    model = Branch
