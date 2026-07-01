from app.core.repository import BaseRepository
from app.modules.billing.models import Invoice, Payment


class InvoiceRepository(BaseRepository[Invoice]):
    model = Invoice


class PaymentRepository(BaseRepository[Payment]):
    model = Payment
