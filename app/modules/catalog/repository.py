from app.core.repository import BaseRepository
from app.modules.catalog.models import Offering


class OfferingRepository(BaseRepository[Offering]):
    model = Offering
