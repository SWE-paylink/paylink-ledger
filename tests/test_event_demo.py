from app.events.demo import publish_demo_event
from app.events.payment_events import PaymentCompleted, event_from_json
from app.events.publisher import PAYMENT_EVENTS_QUEUE


class FakeBroker:
    def __init__(self):
        self.published = []

    def publish(self, queue, body):
        self.published.append((queue, body))


def test_demo_event_is_a_completed_payment_on_the_events_queue():
    broker = FakeBroker()
    assert publish_demo_event(broker) is True
    queue, body = broker.published[0]
    assert queue == PAYMENT_EVENTS_QUEUE
    assert isinstance(event_from_json(body), PaymentCompleted)