import logging

import pytest

from app.events.publisher import PAYMENT_EVENTS_QUEUE
from app.notifications.worker import (
    build_channels,
    run_worker,
    send_push,
    send_sms,
)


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