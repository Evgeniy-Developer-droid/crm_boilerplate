from app.core.repository import BaseRepository
from app.verticals.example.models import BarbershopServiceDetails


class BarbershopServiceDetailsRepository(BaseRepository[BarbershopServiceDetails]):
    model = BarbershopServiceDetails
