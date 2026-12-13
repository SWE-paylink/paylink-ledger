from datetime import datetime, timezone
from decimal import Decimal

from app.events.payment_events import (
    PaymentCompleted,
    PaymentFailed,
    PaymentUnknown,
    event_from_json,
)
from app.events.publisher import PAYMENT_EVENTS_QUEUE, publish_event

NOW = datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc)


class FakeBroker:
    """A pretend RabbitMQ that records what is published."""

    def __init__(self, down: bool = False):
        self.down = down
        self.published = []

    def publish(self, queue: str, body: str) -> None:
        if self.down:
            raise ConnectionError("broker is down")
        self.published.append((queue, body))


def completed_event():
    return PaymentCompleted(
        "p1", "c1", Decimal("350.00"), Decimal("2.50"), Decimal("352.50"), NOW
    )


def test_event_is_sent_to_the_payment_events_queue():
    broker = FakeBroker()
    event = completed_event()
    assert publish_event(event, broker) is True
    assert len(broker.published) == 1
    queue, body = broker.published[0]
    assert queue == PAYMENT_EVENTS_QUEUE
    assert event_from_json(body) == event


def test_broker_down_does_not_raise_and_reports_failure():
    broker = FakeBroker(down=True)
    event = PaymentFailed("p2", "c1", "refused", NOW)
    assert publish_event(event, broker) is False
    assert broker.published == []


def test_every_event_type_can_be_published():
    broker = FakeBroker()
    events = [
        completed_event(),
        PaymentFailed("p2", "c1", "refused", NOW),
        PaymentUnknown("p3", "c1", "REF-1", "timeout", NOW),
    ]
    for event in events:
        publish_event(event, broker)
    assert [event_from_json(body) for _, body in broker.published] == events