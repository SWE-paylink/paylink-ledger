import logging

import pika
from pika.exceptions import AMQPError

logger = logging.getLogger(__name__)
BROKER_ERRORS = (AMQPError, OSError)
PERSISTENT_MESSAGE = 2  # RabbitMQ delivery mode: keep the message on disk

class RabbitMQBroker:
    """Connects the Broker interface to a real RabbitMQ server."""

    def __init__(self, url, connection_factory=None):
        self._url = url
        self._connection_factory = connection_factory or self._open_connection
        self._connection = None
        self._channel = None

    def _open_connection(self):
        return pika.BlockingConnection(pika.URLParameters(self._url))

    def _get_channel(self):
        if self._connection is None or self._connection.is_closed:
            self._connection = self._connection_factory()
            self._channel = self._connection.channel()
        return self._channel

    def _reset(self):
        self._connection = None
        self._channel = None

    def publish(self, queue, body):
        try:
            channel = self._get_channel()
            channel.queue_declare(queue=queue, durable=True)
            channel.basic_publish(
                exchange="",
                routing_key=queue,
                body=body.encode("utf-8"),
                properties=pika.BasicProperties(delivery_mode=PERSISTENT_MESSAGE),
            )
        except BROKER_ERRORS as error:
            self._reset()
            raise ConnectionError(f"RabbitMQ publish failed: {error}") from error

    def subscribe(self, queue, callback):
        def on_message(channel, method, properties, body):
            try:
                callback(body.decode("utf-8"))
            except Exception:
                logger.exception("Message handler failed; the message is dropped")
                channel.basic_nack(delivery_tag=method.delivery_tag, requeue=False)
            else:
                channel.basic_ack(delivery_tag=method.delivery_tag)

        try:
            channel = self._get_channel()
            channel.queue_declare(queue=queue, durable=True)
            channel.basic_qos(prefetch_count=1)
            channel.basic_consume(queue=queue, on_message_callback=on_message)
        except BROKER_ERRORS as error:
            self._reset()
            raise ConnectionError(f"RabbitMQ subscribe failed: {error}") from error

    def run_forever(self):
        try:
            self._get_channel().start_consuming()
        except BROKER_ERRORS as error:
            self._reset()
            raise ConnectionError(f"RabbitMQ connection lost: {error}") from error