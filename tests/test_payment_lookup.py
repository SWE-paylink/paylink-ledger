import uuid
from decimal import Decimal

from app.payments.service import PaymentService


def test_payment_can_be_found_by_reference(session):
    payment = PaymentService(session).create_payment(
        reference="SUPPORT-REF-001",
        idempotency_key="SUPPORT-IDEM-001",
        wallet_id=uuid.uuid4(),
        service_id=uuid.uuid4(),
        bill_amount=Decimal("100.00"),
    )

    found = PaymentService(session).get_by_reference("SUPPORT-REF-001")

    assert found.payment_id == payment.payment_id


def test_unknown_payment_reference_is_not_found(session):
    from app.payments.service import PaymentNotFoundError

    try:
        PaymentService(session).get_by_reference("missing-reference")
    except PaymentNotFoundError:
        pass
    else:
        raise AssertionError("Expected PaymentNotFoundError")
