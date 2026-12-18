import types
from datetime import datetime, timezone

import pytest
from pika.exceptions import AMQPConnectionError

from app.events.payment_events import PaymentFailed
from app.events.publisher import PAYMENT_EVENTS_QUEUE, publish_event
from app.events.rabbitmq_broker import RabbitMQBroker

NOW = datetime(2026, 12, 13, 12, 0, tzinfo=timezone.utc)


class FakeChannel:
    """A pretend pika channel that records what the broker asks it to do."""

    def __init__(self):
        self.declared = []
        self.published = []
        self.consumers = {}
        self.acked = []
        self.nacked = []
        self.prefetch = None

    def queue_declare(self, queue, durable=False, arguments=None):
        self.declared.append((queue, durable, arguments))

    def basic_publish(self, exchange, routing_key, body, properties=None):
        self.published.append((exchange, routing_key, body, properties))

    def basic_qos(self, prefetch_count):
        self.prefetch = prefetch_count

    def basic_consume(self, queue, on_message_callback):
        self.consumers[queue] = on_message_callback

    def basic_ack(self, delivery_tag):
        self.acked.append(delivery_tag)

    def basic_nack(self, delivery_tag, requeue=True):
        self.nacked.append((delivery_tag, requeue))

    def deliver(self, queue, body, tag=1):
        method = types.SimpleNamespace(delivery_tag=tag)
        self.consumers[queue](self, method, None, body)


class FakeConnection:
    def __init__(self):
        self.is_closed = False
        self.fake_channel = FakeChannel()

    def channel(self):
        return self.fake_channel


def broker_with_fake_connection():
    connection = FakeConnection()
    broker = RabbitMQBroker("amqp://unused", connection_factory=lambda: connection)
    return broker, connection.fake_channel


def unreachable():
    raise AMQPConnectionError("no route to host")


def test_publish_sends_a_persistent_message_to_a_durable_queue():
    broker, channel = broker_with_fake_connection()
    broker.publish("payment.events", '{"a": 1}')
    assert any(row[:2] == ("payment.events", True) for row in channel.declared)
    _, routing_key, body, properties = channel.published[0]
    assert routing_key == "payment.events"
    assert body == b'{"a": 1}'
    assert properties.delivery_mode == 2


def test_publish_raises_connection_error_when_rabbitmq_is_unreachable():
    broker = RabbitMQBroker("amqp://unused", connection_factory=unreachable)
    with pytest.raises(ConnectionError):
        broker.publish("payment.events", "{}")


def test_publish_event_returns_false_when_rabbitmq_is_down():
    broker = RabbitMQBroker("amqp://unused", connection_factory=unreachable)
    event = PaymentFailed("p1", "c1", "refused", NOW)
    assert publish_event(event, broker) is False


def test_broker_reconnects_after_a_failure():
    connection = FakeConnection()
    attempts = []

    def flaky():
        attempts.append(1)
        if len(attempts) == 1:
            raise AMQPConnectionError("down")
        return connection

    broker = RabbitMQBroker("amqp://unused", connection_factory=flaky)
    with pytest.raises(ConnectionError):
        broker.publish("payment.events", "{}")
    broker.publish("payment.events", "{}")
    assert len(connection.fake_channel.published) == 1


def test_message_is_acknowledged_after_the_callback_succeeds():
    broker, channel = broker_with_fake_connection()
    received = []
    broker.subscribe(PAYMENT_EVENTS_QUEUE, received.append)
    channel.deliver(PAYMENT_EVENTS_QUEUE, b"hello", tag=7)
    assert received == ["hello"]
    assert channel.acked == [7]


def test_failing_callback_does_not_crash_and_message_is_not_requeued():
    broker, channel = broker_with_fake_connection()

    def broken(body):
        raise RuntimeError("bug in the handler")

    broker.subscribe(PAYMENT_EVENTS_QUEUE, broken)
    channel.deliver(PAYMENT_EVENTS_QUEUE, b"hello", tag=3)
    assert channel.acked == []
    assert channel.nacked == [(3, False)]


def test_subscribe_takes_one_message_at_a_time():
    broker, channel = broker_with_fake_connection()
    broker.subscribe(PAYMENT_EVENTS_QUEUE, lambda body: None)
    assert channel.prefetch == 1


def test_subscribe_can_configure_a_dead_letter_queue():
    broker, _ = broker_with_fake_connection()

    class DeadLetterChannel(FakeChannel):
        def queue_declare(self, queue, durable=False, arguments=None):
            self.declared.append((queue, durable, arguments))

    broker._connection = types.SimpleNamespace(is_closed=False)
    broker._channel = DeadLetterChannel()
    broker.subscribe(PAYMENT_EVENTS_QUEUE, lambda body: None, dead_letter_queue="payment.failures")

    assert broker._channel.declared[0] == ("payment.failures", True, None)
    assert broker._channel.declared[1][0:2] == (PAYMENT_EVENTS_QUEUE, True)
    assert broker._channel.declared[1][2]["x-dead-letter-routing-key"] == "payment.failures"
