import hashlib
import hmac
import json
import logging
import os
import time

from app.biller_integration.adapters.electroco_adapter import ElectroCoAdapter
from app.biller_integration.adapters.aquaco_adapter import AquaCoAdapter
from app.biller_integration.adapters.topupnet_adapter import TopUpNetAdapter
from app.biller_integration.factory.adapter_factory import AdapterFactory
from app.payments.processor import (
    adapter_for_payment_factory,
    process_funds_held_payments,
)
from app.payments.worker import retry_due_unknown_payments

logger = logging.getLogger(__name__)

DEFAULT_INTERVAL_SECONDS = 5


def hmac_signer(secret):
    """Sign a request body (ElectroCo v2 asks for signed requests)."""

    def sign(payload):
        body = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        return hmac.new(secret.encode(), body.encode(), hashlib.sha256).hexdigest()

    return sign


def build_adapter_factory():
    electroco_url = os.getenv("ELECTROCO_URL", "http://electroco:5001")
    electroco_key = os.getenv("ELECTROCO_SIGNING_KEY", "dev-signing-key")
    return AdapterFactory(
        {
            "ElectroCo": ElectroCoAdapter(electroco_url, hmac_signer(electroco_key)),
            "AquaCo": AquaCoAdapter(os.getenv("AQUACO_URL", "http://aquaco:5002")),
            "TopUpNet": TopUpNetAdapter(
                os.getenv("TOPUPNET_URL", "http://topupnet:5003")
            ),
        }
    )


def run_once(session_factory, adapter_factory, broker_factory):
    session = session_factory()
    try:
        broker = broker_factory()
        process_funds_held_payments(session, adapter_factory, broker=broker)
        retry_due_unknown_payments(
            session,
            adapter_for_payment_factory(session, adapter_factory),
            broker=broker,
        )
    finally:
        session.close()


def run_forever(
    session_factory,
    adapter_factory,
    broker_factory,
    interval=DEFAULT_INTERVAL_SECONDS,
    sleep=time.sleep,
    ticks=None,
):
    count = 0
    while ticks is None or count < ticks:
        try:
            run_once(session_factory, adapter_factory, broker_factory)
        except Exception:
            logger.exception("Payment runner tick failed")
        count += 1
        sleep(interval)


def main():
    from app.database import SessionLocal
    from app.events.rabbitmq_broker import RabbitMQBroker

    logging.basicConfig(level=logging.INFO)
    url = os.environ["RABBITMQ_URL"]
    run_forever(SessionLocal, build_adapter_factory(), lambda: RabbitMQBroker(url))


if __name__ == "__main__":
    main()
