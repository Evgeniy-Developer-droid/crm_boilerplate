from app.core.service import CRUDService
from app.modules.billing.models import Invoice, Payment
from app.modules.billing.repository import InvoiceRepository, PaymentRepository


class InvoiceService(CRUDService[Invoice]):
    repository_cls = InvoiceRepository
    not_found_message = "Invoice not found"


class PaymentService(CRUDService[Payment]):
    repository_cls = PaymentRepository
    not_found_message = "Payment not found"
