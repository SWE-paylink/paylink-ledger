import itertools
from decimal import Decimal

from app.accounts.service import AccountService
from app.biller_integration.factory.adapter_factory import AdapterFactory
from app.biller_integration.interfaces.biller_adapter import BillerAdapter
from app.biller_integration.schemas.biller_responses import BillerResponse, BillerStatus
from app.catalog.models import Biller, BillerService
from app.events.payment_events import PaymentCompleted, event_from_json
from app.events.publisher import PAYMENT_EVENTS_QUEUE
from app.ledger.service import LedgerService
from app.payments.processor import process_funds_held_payments
from app.payments.runner import run_once
from app.payments.service import PaymentService

_counter = itertools.count(1)
SUCCESS = BillerResponse(BillerStatus.SUCCESS, "paid")


class FakeAdapter(BillerAdapter):
    """A pretend biller that records what it is asked to pay."""

    def __init__(self, response):
        self.response = response
        self.pay_calls = []

    def inquire(self, service_id, customer_inputs):
        return self.response

    def pay(self, payment_data):
        self.pay_calls.append(payment_data)
        return self.response


class FakeBroker:
    def __init__(self):
        self.published = []

    def publish(self, queue, body):
        self.published.append((queue, body))


class KeepOpen:
    """Lets the test session be used by code that closes its session."""

    def __init__(self, session):
        self._session = session

    def close(self):
        pass

    def __getattr__(self, name):
        return getattr(self._session, name)


def factory_with(adapter):
    return AdapterFactory({"ElectroCo": adapter})


def make_service(session, biller_name="ElectroCo"):
    biller = Biller(name=biller_name)
    session.add(biller)
    session.flush()
    service = BillerService(
        biller_id=biller.biller_id,
        name="Electricity bill",
        min_amount=Decimal("5.00"),
        max_amount=Decimal("10000.00"),
    )
    session.add(service)
    session.commit()
    return service


def make_payment(session, service, hold=True):
    """A payment of 100.00 + 2.50 fee from a wallet that has 150.00."""
    n = next(_counter)
    account = AccountService(session).register("Pay User", f"010{n:08d}")
    wallet_id = account.wallet.wallet_id
    LedgerService(session).top_up(wallet_id, "150.00", "CARD", card_token="tok_visa")
    payments = PaymentService(session)
    payment = payments.create_payment(
        reference=f"PRC-{n}",
        idempotency_key=f"idem-prc-{n}",
        wallet_id=wallet_id,
        service_id=service.service_id,
        bill_amount=Decimal("100.00"),
        fee_amount=Decimal("2.50"),
    )
    if hold:
        payments.hold_payment(payment.payment_id)
    return payment


def balance_of(session, payment):
    balance = LedgerService(session).balance(payment.wallet_id)
    return balance.available, balance.held


def test_a_held_payment_is_sent_to_the_biller_and_completed(session):
    payment = make_payment(session, make_service(session))
    process_funds_held_payments(session, factory_with(FakeAdapter(SUCCESS)))
    session.refresh(payment)
    assert payment.status == "Completed"
    assert balance_of(session, payment) == (Decimal("47.50"), Decimal("0.00"))


def test_the_biller_gets_the_reference_and_the_bill_amount_not_the_total(session):
    service = make_service(session)
    payment = make_payment(session, service)
    adapter = FakeAdapter(SUCCESS)
    process_funds_held_payments(session, factory_with(adapter))
    call = adapter.pay_calls[0]
    assert call["paylink_reference"] == payment.reference
    assert Decimal(call["amount"]) == Decimal("100.00")
    assert call["service_id"] == str(service.service_id)


def test_a_refused_payment_fails_and_the_hold_is_released(session):
    payment = make_payment(session, make_service(session))
    refused = FakeAdapter(BillerResponse(BillerStatus.FAILURE, "refused"))
    process_funds_held_payments(session, factory_with(refused))
    session.refresh(payment)
    assert payment.status == "Failed"
    assert balance_of(session, payment) == (Decimal("150.00"), Decimal("0.00"))


def test_no_answer_makes_the_payment_unknown_and_keeps_the_hold(session):
    payment = make_payment(session, make_service(session))
    silent = FakeAdapter(BillerResponse(BillerStatus.PENDING, "timed out"))
    process_funds_held_payments(session, factory_with(silent))
    session.refresh(payment)
    assert payment.status == "Unknown"
    assert balance_of(session, payment) == (Decimal("47.50"), Decimal("102.50"))


def test_the_payment_event_is_published_for_the_notifications(session):
    payment = make_payment(session, make_service(session))
    broker = FakeBroker()
    process_funds_held_payments(session, factory_with(FakeAdapter(SUCCESS)), broker=broker)
    queue, body = broker.published[0]
    assert queue == PAYMENT_EVENTS_QUEUE
    event = event_from_json(body)
    assert isinstance(event, PaymentCompleted)
    assert event.payment_id == str(payment.payment_id)


def test_a_payment_that_is_not_held_is_left_alone(session):
    payment = make_payment(session, make_service(session), hold=False)
    adapter = FakeAdapter(SUCCESS)
    process_funds_held_payments(session, factory_with(adapter))
    session.refresh(payment)
    assert payment.status == "Initiated"
    assert adapter.pay_calls == []


def test_an_unknown_biller_is_skipped_and_the_other_payments_go_on(session):
    stuck = make_payment(session, make_service(session, "Nowhere"))
    fine = make_payment(session, make_service(session, "ElectroCo"))
    process_funds_held_payments(session, factory_with(FakeAdapter(SUCCESS)))
    session.refresh(stuck)
    session.refresh(fine)
    assert stuck.status == "FundsHeld"
    assert fine.status == "Completed"


def test_running_twice_pays_the_biller_only_once(session):
    make_payment(session, make_service(session))
    adapter = FakeAdapter(SUCCESS)
    process_funds_held_payments(session, factory_with(adapter))
    process_funds_held_payments(session, factory_with(adapter))
    assert len(adapter.pay_calls) == 1


def test_one_runner_tick_processes_a_held_payment(session):
    payment = make_payment(session, make_service(session))
    run_once(
        lambda: KeepOpen(session),
        factory_with(FakeAdapter(SUCCESS)),
        lambda: FakeBroker(),
    )
    session.refresh(payment)
    assert payment.status == "Completed"