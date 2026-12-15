from datetime import datetime, timezone
from decimal import Decimal

from app.events.payment_events import PaymentCompleted, PaymentFailed, PaymentUnknown
from app.events.publisher import PAYMENT_EVENTS_QUEUE, publish_event
from app.notifications.consumer import start_notification_consumer

NOW = datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc)


class InMemoryBroker:
    """A pretend RabbitMQ: whatever is published is handed to the subscribers."""

    def __init__(self):
        self.subscribers = {}

    def subscribe(self, queue, callback):
        self.subscribers.setdefault(queue, []).append(callback)

    def publish(self, queue, body):
        for callback in self.subscribers.get(queue, []):
            callback(body)


class FakeChannel:
    """A pretend SMS or push provider that records what it sends."""

    def __init__(self, failures_before_success=0):
        self.failures_left = failures_before_success
        self.calls = 0
        self.sent = []

    def send(self, customer_id, text):
        self.calls += 1
        if self.failures_left > 0:
            self.failures_left -= 1
            raise ConnectionError("provider is down")
        self.sent.append((customer_id, text))


def completed_event():
    return PaymentCompleted(
        "p1", "c1", Decimal("350.00"), Decimal("2.50"), Decimal("352.50"), NOW
    )


def test_completed_payment_reaches_the_customer_through_the_broker():
    broker, sms = InMemoryBroker(), FakeChannel()
    start_notification_consumer(broker, {"sms": sms.send})
    assert publish_event(completed_event(), broker) is True
    assert sms.sent == [("c1", "Your payment of 352.50 EGP was completed.")]


def test_failed_payment_reason_reaches_the_customer():
    broker, sms = InMemoryBroker(), FakeChannel()
    start_notification_consumer(broker, {"sms": sms.send})
    publish_event(PaymentFailed("p2", "c1", "AquaCo refused the payment", NOW), broker)
    assert "AquaCo refused the payment" in sms.sent[0][1]


def test_unknown_payment_sends_nothing():
    broker, sms = InMemoryBroker(), FakeChannel()
    start_notification_consumer(broker, {"sms": sms.send})
    publish_event(PaymentUnknown("p3", "c1", "REF-1", "timeout", NOW), broker)
    assert sms.calls == 0


def test_sms_provider_down_does_not_stop_push_or_the_payment():
    broker = InMemoryBroker()
    sms, push = FakeChannel(failures_before_success=100), FakeChannel()
    start_notification_consumer(broker, {"sms": sms.send, "push": push.send})
    assert publish_event(completed_event(), broker) is True
    assert sms.calls == 4
    assert len(push.sent) == 1


def test_unreadable_message_does_not_stop_the_consumer():
    broker, sms = InMemoryBroker(), FakeChannel()
    start_notification_consumer(broker, {"sms": sms.send})
    broker.publish(PAYMENT_EVENTS_QUEUE, "this is not json")
    publish_event(completed_event(), broker)
    assert len(sms.sent) == 1


def test_consumer_passes_results_to_the_saver():
    broker, sms = InMemoryBroker(), FakeChannel()
    saved = []
    start_notification_consumer(
        broker,
        {"sms": sms.send},
        on_results=lambda payment_id, message, results: saved.append(payment_id),
    )
    publish_event(completed_event(), broker)
    assert saved == ["p1"]