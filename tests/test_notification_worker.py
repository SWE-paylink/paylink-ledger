import logging

import pytest

from app.events.publisher import PAYMENT_EVENTS_QUEUE
from app.notifications.worker import (
    build_channels,
    make_result_saver,
    run_worker,
    send_push,
    send_sms,
)
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import select

from app.events.payment_events import PaymentCompleted, event_to_json
from app.notifications.models import Notification
from app.notifications.retry import SendResult

NOW = datetime(2026, 12, 15, 12, 0, tzinfo=timezone.utc)

class FakeBroker:
    """A pretend broker that records what the worker asks it to do."""

    def __init__(self):
        self.subscribed = []
        self.consuming = False

    def subscribe(self, queue, callback):
        self.subscribed.append(queue)

    def run_forever(self):
        self.consuming = True


def test_worker_subscribes_to_the_payment_events_queue_and_starts_consuming():
    broker = FakeBroker()
    run_worker(lambda: broker, build_channels(), sleep=lambda seconds: None)
    assert broker.subscribed == [PAYMENT_EVENTS_QUEUE]
    assert broker.consuming is True


def test_worker_retries_until_the_broker_is_ready():
    broker, failures, sleeps = FakeBroker(), [2], []

    def factory():
        if failures[0] > 0:
            failures[0] -= 1
            raise ConnectionError("broker not ready")
        return broker

    run_worker(factory, build_channels(), attempts=5, delay=3, sleep=sleeps.append)
    assert broker.consuming is True
    assert sleeps == [3, 3]


def test_worker_gives_up_after_the_last_attempt():
    sleeps = []

    def factory():
        raise ConnectionError("broker is down")

    with pytest.raises(ConnectionError):
        run_worker(factory, build_channels(), attempts=3, delay=2, sleep=sleeps.append)
    assert sleeps == [2, 2]


def test_console_channels_write_the_message_to_the_log(caplog):
    caplog.set_level(logging.INFO)
    send_sms("c1", "Your payment of 352.50 EGP was completed.")
    send_push("c1", "Your payment of 352.50 EGP was completed.")
    assert "SMS to c1" in caplog.text
    assert "PUSH to c1" in caplog.text
    assert "352.50" in caplog.text


def test_channels_include_sms_and_push():
    assert set(build_channels()) == {"sms", "push"}


class DeliveringBroker(FakeBroker):
    """A fake broker that hands one message to the subscriber when consuming starts."""

    def __init__(self, body):
        super().__init__()
        self.body = body
        self.callback = None

    def subscribe(self, queue, callback):
        super().subscribe(queue, callback)
        self.callback = callback

    def run_forever(self):
        super().run_forever()
        self.callback(self.body)


def test_worker_stores_the_result_of_every_channel(session):
    event = PaymentCompleted(
        "p1", "c1", Decimal("350.00"), Decimal("2.50"), Decimal("352.50"), NOW
    )
    broker = DeliveringBroker(event_to_json(event))
    run_worker(
        lambda: broker,
        build_channels(),
        sleep=lambda seconds: None,
        on_results=make_result_saver(lambda: session),
    )
    saved = session.scalars(select(Notification).order_by(Notification.channel)).all()
    assert [(n.channel, n.status) for n in saved] == [
        ("push", "delivered"),
        ("sms", "delivered"),
    ]
    assert all(n.payment_id == "p1" for n in saved)


def test_a_storage_failure_is_logged_and_does_not_raise(session, caplog):
    saver = make_result_saver(lambda: session)
    saver("p1", "text", {"sms": SendResult("bogus", 1)})
    assert session.scalars(select(Notification)).all() == []
    assert "Could not store" in caplog.text  