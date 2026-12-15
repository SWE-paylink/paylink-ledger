import logging

from app.events.publisher import PAYMENT_EVENTS_QUEUE
from app.notifications.handler import handle_payment_event
UNREADABLE_EVENT_ERRORS = (ValueError, KeyError)  # bad JSON, unknown type, missing field
logger = logging.getLogger(__name__)


def start_notification_consumer(broker, channels, queue=PAYMENT_EVENTS_QUEUE, on_results=None):
    def on_message(body):
        try:
            handle_payment_event(body, channels, on_results)
        except UNREADABLE_EVENT_ERRORS:
            logger.warning("Ignoring an unreadable payment event")

    broker.subscribe(queue, on_message)