import logging
import os
import time

from app.notifications.consumer import start_notification_consumer
from app.notifications.store import save_notification_results
DEFAULT_ATTEMPTS = 10
DEFAULT_DELAY_SECONDS = 3
NOTIFICATION_FAILURE_QUEUE = "notification.failures"
logger = logging.getLogger(__name__)


def send_sms(customer_id, text):
    logger.info("SMS to %s: %s", customer_id, text)


def send_push(customer_id, text):
    logger.info("PUSH to %s: %s", customer_id, text)


def build_channels():
    return {"sms": send_sms, "push": send_push}


def run_worker(
    broker_factory,
    channels,
    attempts=DEFAULT_ATTEMPTS,
    delay=DEFAULT_DELAY_SECONDS,
    sleep=time.sleep,
    on_results=None,
    dead_letter_queue=None,
):
    for attempt in range(1, attempts + 1):
        try:
            broker = broker_factory()
            start_notification_consumer(
                broker,
                channels,
                on_results=on_results,
                dead_letter_queue=dead_letter_queue,
            )
            broker.run_forever()
            return
        except ConnectionError as error:
            logger.warning(
                "Broker unavailable (attempt %s of %s): %s", attempt, attempts, error
            )
            if attempt == attempts:
                raise
            sleep(delay)


def make_result_saver(session_factory):
    def save(payment_id, message, results):
        session = session_factory()
        try:
            save_notification_results(session, payment_id, message, results)
        except Exception:
            session.rollback()
            logger.exception(
                "Could not store the notification results for payment %s", payment_id
            )
        finally:
            session.close()

    return save


def main():
    from app.database import SessionLocal
    from app.events.rabbitmq_broker import RabbitMQBroker

    logging.basicConfig(level=logging.INFO)
    url = os.environ["RABBITMQ_URL"]
    run_worker(
        lambda: RabbitMQBroker(url),
        build_channels(),
        on_results=make_result_saver(SessionLocal),
        dead_letter_queue=NOTIFICATION_FAILURE_QUEUE,
    )

if __name__ == "__main__":
    main()
