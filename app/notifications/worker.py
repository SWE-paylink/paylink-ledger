import logging
import os
import time

from app.notifications.consumer import start_notification_consumer
DEFAULT_ATTEMPTS = 10
DEFAULT_DELAY_SECONDS = 3
logger = logging.getLogger(__name__)


def send_sms(customer_id, text):
    logger.info("SMS to %s: %s", customer_id, text)


def send_push(customer_id, text):
    logger.info("PUSH to %s: %s", customer_id, text)


def build_channels():
    return {"sms": send_sms, "push": send_push}


def run_worker(broker_factory, channels, attempts=DEFAULT_ATTEMPTS, delay=DEFAULT_DELAY_SECONDS, sleep=time.sleep):
    for attempt in range(1, attempts + 1):
        try:
            broker = broker_factory()
            start_notification_consumer(broker, channels)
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
    raise NotImplementedError


def main():
    from app.events.rabbitmq_broker import RabbitMQBroker

    logging.basicConfig(level=logging.INFO)
    url = os.environ["RABBITMQ_URL"]
    run_worker(lambda: RabbitMQBroker(url), build_channels())


if __name__ == "__main__":
    main()