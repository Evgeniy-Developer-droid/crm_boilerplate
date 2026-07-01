from app.core.service import CRUDService
from app.modules.deals.models import Deal
from app.modules.deals.repository import DealRepository


class DealService(CRUDService[Deal]):
    repository_cls = DealRepository
    not_found_message = "Deal not found"
