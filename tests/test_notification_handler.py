from datetime import datetime, timezone
from decimal import Decimal

from app.events.payment_events import (
    PaymentCompleted,
    PaymentFailed,
    PaymentUnknown,
    event_to_json,
)
from app.notifications.handler import handle_payment_event

NOW = datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc)


class FakeChannel:
    """A pretend SMS or push provider that records what it sends."""

    def __init__(self, failures_before_success: int = 0):
        self.failures_left = failures_before_success
        self.calls = 0
        self.sent = []

    def send(self, customer_id: str, text: str) -> None:
        self.calls += 1
        if self.failures_left > 0:
            self.failures_left -= 1
            raise ConnectionError("provider is down")
        self.sent.append((customer_id, text))


def completed_body():
    event = PaymentCompleted(
        "p1", "c1", Decimal("350.00"), Decimal("2.50"), Decimal("352.50"), NOW
    )
    return event_to_json(event)


def test_completed_payment_sends_sms_and_push():
    sms, push = FakeChannel(), FakeChannel()
    results = handle_payment_event(
        completed_body(), {"sms": sms.send, "push": push.send}
    )
    assert results["sms"].status == "delivered"
    assert results["push"].status == "delivered"
    assert sms.sent == [("c1", "Your payment of 352.50 EGP was completed.")]
    assert push.sent == sms.sent


def test_failed_payment_message_contains_the_reason():
    sms = FakeChannel()
    body = event_to_json(
        PaymentFailed("p2", "c1", "AquaCo refused the payment", NOW)
    )
    handle_payment_event(body, {"sms": sms.send})
    assert "AquaCo refused the payment" in sms.sent[0][1]


def test_unknown_payment_sends_nothing():
    sms = FakeChannel()
    body = event_to_json(PaymentUnknown("p3", "c1", "REF-1", "timeout", NOW))
    results = handle_payment_event(body, {"sms": sms.send})
    assert results == {}
    assert sms.calls == 0


def test_sms_provider_down_does_not_stop_push():
    sms, push = FakeChannel(failures_before_success=100), FakeChannel()
    results = handle_payment_event(
        completed_body(), {"sms": sms.send, "push": push.send}
    )
    assert results["sms"].status == "undelivered"
    assert results["sms"].attempts == 4
    assert results["push"].status == "delivered"


def test_results_are_passed_to_the_saver():
    sms = FakeChannel()
    saved = []
    handle_payment_event(
        completed_body(),
        {"sms": sms.send},
        on_results=lambda payment_id, message, results: saved.append(
            (payment_id, message, results)
        ),
    )
    payment_id, message, results = saved[0]
    assert payment_id == "p1"
    assert message == "Your payment of 352.50 EGP was completed."
    assert results["sms"].status == "delivered"


def test_unknown_payment_saves_nothing():
    sms = FakeChannel()
    saved = []
    body = event_to_json(PaymentUnknown("p3", "c1", "REF-1", "timeout", NOW))
    handle_payment_event(
        body, {"sms": sms.send}, on_results=lambda *args: saved.append(args)
    )
    assert saved == []