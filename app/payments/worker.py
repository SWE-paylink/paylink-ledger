"""Small retry worker for due Unknown payments.

The deployment can call ``retry_due_unknown_payments`` from a scheduler. The
worker only re-queries payments whose next retry time has arrived; settlement
is delegated to ``PaymentService`` so wallet and state rules stay in one place.
"""

from datetime import datetime, timezone
from typing import Callable

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.biller_integration.interfaces.biller_adapter import BillerAdapter
from app.events.broker import Broker
from app.payments.models import Payment
from app.payments.service import PaymentService
from app.payments.states import PaymentState


def retry_due_unknown_payments(
    session: Session,
    adapter_for_payment: Callable[[Payment], BillerAdapter],
    *,
    now: datetime | None = None,
    broker: Broker | None = None,
) -> list[Payment]:
    """Resolve every Unknown payment whose scheduled retry is due."""
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)

    due = list(
        session.scalars(
            select(Payment)
            .where(
                Payment.status == PaymentState.UNKNOWN.value,
                Payment.next_retry_at.is_not(None),
                Payment.next_retry_at <= current,
                Payment.retry_count < len(PaymentService.RETRY_DELAYS_MINUTES),
            )
            .order_by(Payment.next_retry_at)
        )
    )
    service = PaymentService(session)
    return [
        service.resolve_unknown(
            payment.payment_id,
            adapter_for_payment(payment),
            payment.customer_inputs,
            broker=broker,
        )
        for payment in due
    ]
