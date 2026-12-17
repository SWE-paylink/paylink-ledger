import uuid
from decimal import Decimal

import pytest

from app.payments.models import PaymentStatusHistory
from app.payments.service import IdempotencyConflictError, PaymentService
from app.payments.states import InvalidPaymentTransition, PaymentState
from app.accounts.service import AccountService
from app.ledger.service import LedgerService
from app.biller_integration.schemas.biller_responses import BillerResponse, BillerStatus
from app.events.payment_events import PaymentCompleted, PaymentFailed, PaymentUnknown, event_from_json
from app.payments.worker import retry_due_unknown_payments


def _request():
    return {
        "reference": "PAY-001",
        "idempotency_key": "idem-001",
        "wallet_id": uuid.uuid4(),
        "service_id": uuid.uuid4(),
        "bill_amount": Decimal("100.00"),
        "fee_amount": Decimal("2.50"),
    }


def test_same_idempotency_key_returns_the_original_payment(session):
    request = _request()
    first = PaymentService(session).create_payment(**request)
    second = PaymentService(session).create_payment(**request)

    assert second.payment_id == first.payment_id
    assert second.total_amount == Decimal("102.50")
    assert session.query(type(first)).count() == 1
    assert session.query(PaymentStatusHistory).count() == 1


def test_payment_persists_customer_inputs_for_safe_retry(session):
    request = _request()
    request["customer_inputs"] = {"meter_number": "12345"}

    payment = PaymentService(session).create_payment(**request)

    assert payment.customer_inputs == {"meter_number": "12345"}


def test_reusing_key_for_different_request_is_rejected(session):
    request = _request()
    PaymentService(session).create_payment(**request)
    request["bill_amount"] = Decimal("200.00")

    with pytest.raises(IdempotencyConflictError):
        PaymentService(session).create_payment(**request)


def test_transition_updates_payment_and_records_history(session):
    payment = PaymentService(session).create_payment(**_request())

    PaymentService(session).transition_payment(payment.payment_id, PaymentState.FUNDS_HELD)

    assert payment.status == PaymentState.FUNDS_HELD.value
    history = session.query(PaymentStatusHistory).order_by(PaymentStatusHistory.changed_at).all()
    assert [(row.previous_status, row.new_status) for row in history] == [
        (None, "Initiated"),
        ("Initiated", "FundsHeld"),
    ]


def test_invalid_persisted_transition_is_rejected(session):
    payment = PaymentService(session).create_payment(**_request())

    with pytest.raises(InvalidPaymentTransition):
        PaymentService(session).transition_payment(payment.payment_id, PaymentState.COMPLETED)


def test_holding_payment_reserves_total_and_changes_state(session):
    account = AccountService(session).register("Payment User", "01000000001")
    LedgerService(session).top_up(account.wallet.wallet_id, "150.00", "CARD", card_token="tok_visa")
    request = _request()
    request["wallet_id"] = account.wallet.wallet_id
    payment = PaymentService(session).create_payment(**request)

    hold = PaymentService(session).hold_payment(payment.payment_id)

    assert hold.amount == Decimal("102.50")
    assert payment.status == PaymentState.FUNDS_HELD.value
    balance = LedgerService(session).balance(account.wallet.wallet_id)
    assert balance.available == Decimal("47.50")
    assert balance.held == Decimal("102.50")


class FakeAdapter:
    def __init__(self, response, inquiry_response=None):
        self.response = response
        self.inquiry_response = inquiry_response or response
        self.last_payment_data = None
        self.last_inquiry_data = None

    def pay(self, payment_data):
        self.last_payment_data = payment_data
        return self.response

    def inquire(self, service_id, customer_inputs):
        self.last_inquiry_data = customer_inputs
        return self.inquiry_response


class FakeBroker:
    def __init__(self):
        self.messages = []

    def publish(self, queue, body):
        self.messages.append((queue, body))

    def subscribe(self, queue, callback):
        pass


def _held_payment(session):
    account = AccountService(session).register("Biller User", "01000000002")
    LedgerService(session).top_up(account.wallet.wallet_id, "150.00", "CARD", card_token="tok_visa")
    request = _request()
    request["wallet_id"] = account.wallet.wallet_id
    payment = PaymentService(session).create_payment(**request)
    PaymentService(session).hold_payment(payment.payment_id)
    return payment, account.wallet.wallet_id


def test_successful_biller_call_charges_hold(session):
    payment, wallet_id = _held_payment(session)
    broker = FakeBroker()

    result = PaymentService(session, broker=broker).process_with_biller(
        payment.payment_id,
        FakeAdapter(BillerResponse(BillerStatus.SUCCESS, "paid")),
        {"customer_number": "123"},
    )

    assert result.status == PaymentState.COMPLETED.value
    assert LedgerService(session).balance(wallet_id).held == Decimal("0.00")
    assert isinstance(event_from_json(broker.messages[0][1]), PaymentCompleted)


def test_biller_receives_bill_amount_without_fee(session):
    payment, _ = _held_payment(session)
    adapter = FakeAdapter(BillerResponse(BillerStatus.SUCCESS, "paid"))

    PaymentService(session).process_with_biller(payment.payment_id, adapter, {})

    assert adapter.last_payment_data["amount"] == "100.00"


def test_failed_biller_call_releases_hold(session):
    payment, wallet_id = _held_payment(session)
    broker = FakeBroker()

    result = PaymentService(session).process_with_biller(
        payment.payment_id,
        FakeAdapter(BillerResponse(BillerStatus.FAILURE, "rejected")),
        {},
        broker=broker,
    )

    assert result.status == PaymentState.FAILED.value
    assert LedgerService(session).balance(wallet_id).available == Decimal("150.00")
    assert isinstance(event_from_json(broker.messages[0][1]), PaymentFailed)


def test_pending_biller_call_becomes_unknown_and_keeps_hold(session):
    payment, wallet_id = _held_payment(session)
    broker = FakeBroker()

    result = PaymentService(session).process_with_biller(
        payment.payment_id,
        FakeAdapter(BillerResponse(BillerStatus.PENDING, "timeout")),
        {},
        broker=broker,
    )

    assert result.status == PaymentState.UNKNOWN.value
    assert result.retry_count == 0
    assert result.next_retry_at is not None
    assert LedgerService(session).balance(wallet_id).held == Decimal("102.50")
    assert isinstance(event_from_json(broker.messages[0][1]), PaymentUnknown)


def test_unknown_payment_stops_after_three_pending_requeries(session):
    payment, _ = _held_payment(session)
    service = PaymentService(session)
    service.process_with_biller(
        payment.payment_id,
        FakeAdapter(BillerResponse(BillerStatus.PENDING, "timeout")),
        {},
    )
    adapter = FakeAdapter(BillerResponse(BillerStatus.PENDING, "still pending"))

    for expected_count in (1, 2, 3):
        result = service.resolve_unknown(payment.payment_id, adapter, {})
        assert result.status == PaymentState.UNKNOWN.value
        assert result.retry_count == expected_count

    assert result.next_retry_at is None


def test_retry_worker_processes_only_due_unknown_payments(session):
    payment, _ = _held_payment(session)
    service = PaymentService(session)
    service.process_with_biller(
        payment.payment_id,
        FakeAdapter(BillerResponse(BillerStatus.PENDING, "timeout")),
        {},
    )
    payment.next_retry_at = payment.updated_at
    payment.customer_inputs = {"meter_number": "12345"}
    session.commit()
    adapter = FakeAdapter(
        BillerResponse(BillerStatus.PENDING, "still pending"),
        BillerResponse(BillerStatus.SUCCESS, "confirmed"),
    )

    results = retry_due_unknown_payments(
        session,
        lambda _: adapter,
    )

    assert len(results) == 1
    assert results[0].status == PaymentState.COMPLETED.value
    assert adapter.last_inquiry_data["meter_number"] == "12345"
    assert adapter.last_inquiry_data["payment_id"] == str(payment.payment_id)
    assert adapter.last_inquiry_data["reference"] == payment.reference


def test_unknown_payment_resolves_to_completed_and_charges_hold(session):
    payment, wallet_id = _held_payment(session)
    PaymentService(session).process_with_biller(
        payment.payment_id,
        FakeAdapter(BillerResponse(BillerStatus.PENDING, "timeout")),
        {},
    )

    result = PaymentService(session).resolve_unknown(
        payment.payment_id,
        FakeAdapter(
            BillerResponse(BillerStatus.PENDING, "still pending"),
            BillerResponse(BillerStatus.SUCCESS, "confirmed"),
        ),
        {},
    )

    assert result.status == PaymentState.COMPLETED.value
    assert LedgerService(session).balance(wallet_id).held == Decimal("0.00")


def test_unknown_payment_resolves_to_failed_and_releases_hold(session):
    payment, wallet_id = _held_payment(session)
    PaymentService(session).process_with_biller(
        payment.payment_id,
        FakeAdapter(BillerResponse(BillerStatus.PENDING, "timeout")),
        {},
    )

    result = PaymentService(session).resolve_unknown(
        payment.payment_id,
        FakeAdapter(
            BillerResponse(BillerStatus.PENDING, "still pending"),
            BillerResponse(BillerStatus.FAILURE, "not found"),
        ),
        {},
    )

    assert result.status == PaymentState.FAILED.value
    assert LedgerService(session).balance(wallet_id).available == Decimal("150.00")
