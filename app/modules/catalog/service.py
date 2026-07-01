from app.core.service import CRUDService
from app.modules.catalog.models import Offering
from app.modules.catalog.repository import OfferingRepository


class OfferingService(CRUDService[Offering]):
    repository_cls = OfferingRepository
    not_found_message = "Offering not found"
