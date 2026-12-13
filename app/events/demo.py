import os
from datetime import datetime, timezone
from decimal import Decimal

from app.events.payment_events import PaymentCompleted
from app.events.publisher import publish_event


def publish_demo_event(broker):
    event = PaymentCompleted(
        "demo-payment",
        "c-demo",
        Decimal("350.00"),
        Decimal("2.50"),
        Decimal("352.50"),
        datetime.now(timezone.utc),
    )
    return publish_event(event, broker)


def main():
    from app.events.rabbitmq_broker import RabbitMQBroker

    ok = publish_demo_event(RabbitMQBroker(os.environ["RABBITMQ_URL"]))
    print("published" if ok else "broker unavailable")


if __name__ == "__main__":
    main()