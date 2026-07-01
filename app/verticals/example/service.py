from app.core.service import CRUDService
from app.verticals.example.models import BarbershopServiceDetails
from app.verticals.example.repository import BarbershopServiceDetailsRepository


class BarbershopServiceDetailsService(CRUDService[BarbershopServiceDetails]):
    repository_cls = BarbershopServiceDetailsRepository
    not_found_message = "Barbershop service details not found"
