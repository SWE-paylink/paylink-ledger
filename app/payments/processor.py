import logging
import os

from sqlalchemy import select

from app.catalog.models import BillerService
from app.payments.models import Payment
from app.payments.service import PaymentError, PaymentService
from app.payments.states import PaymentState

logger = logging.getLogger(__name__)


def adapter_for_payment_factory(session, adapter_factory):
    """Return a function that picks the biller adapter of a payment from its service."""

    def adapter_for(payment):
        service = session.get(BillerService, payment.service_id)
        if service is None:
            raise PaymentError(f"No biller service {payment.service_id}")
        return adapter_factory.get_adapter(service.biller.name)

    return adapter_for


def payment_data_for(payment):
    """What the biller needs. It gets the bill amount; the fee stays with PayLink."""
    data = {
        "paylink_reference": payment.reference,
        "service_id": str(payment.service_id),
        "amount": str(payment.bill_amount),
    }
    data["callback_url"] = os.getenv(
        "PAYLINK_TOPUPNET_CALLBACK_URL",
        "http://app:8000/api/payments/topupnet/callback",
    )
    return data


def process_funds_held_payments(session, adapter_factory, broker=None):
    held = list(
        session.scalars(
            select(Payment)
            .where(Payment.status == PaymentState.FUNDS_HELD.value)
            .order_by(Payment.created_at)
        )
    )
    adapter_for = adapter_for_payment_factory(session, adapter_factory)
    service = PaymentService(session)
    processed = []
    for payment in held:
        reference = payment.reference
        try:
            processed.append(
                service.process_with_biller(
                    payment.payment_id,
                    adapter_for(payment),
                    payment_data_for(payment),
                    broker=broker,
                )
            )
        except (PaymentError, ValueError) as error:
            session.rollback()
            logger.warning("Could not process payment %s: %s", reference, error)
    return processed
