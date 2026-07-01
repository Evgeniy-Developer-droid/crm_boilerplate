from app.core.repository import BaseRepository
from app.modules.deals.models import Deal


class DealRepository(BaseRepository[Deal]):
    model = Deal
