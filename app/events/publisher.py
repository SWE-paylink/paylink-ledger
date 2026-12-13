import logging
from app.events.broker import Broker
from app.events.payment_events import event_to_json

PAYMENT_EVENTS_QUEUE = "payment.events"

logger = logging.getLogger(__name__)


def publish_event(event, broker: Broker, queue=PAYMENT_EVENTS_QUEUE):
    try:
        broker.publish(queue, event_to_json(event))
    except ConnectionError:
        logger.warning(
            "Could not publish %s: broker unavailable", type(event).__name__
        )
        return False
    return True