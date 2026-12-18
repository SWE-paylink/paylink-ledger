"""RabbitMQ worker for downloading and applying settlement files."""

import json
import logging
import os
from datetime import date

import requests

from app.database import SessionLocal
from app.events.rabbitmq_broker import RabbitMQBroker
from app.reconciliation.service import ReconciliationService

logger = logging.getLogger(__name__)
REQUEST_QUEUE = "reconciliation.requests"
FAILURE_QUEUE = "reconciliation.failures"


def settlement_url(biller_name: str, file_day: date) -> str:
    env_name = f"{biller_name.upper().replace(' ', '_')}_URL"
    base = os.getenv(env_name)
    if not base:
        base = {
            "ElectroCo": "http://electroco:5001",
            "AquaCo": "http://aquaco:5002",
            "TopUpNet": "http://topupnet:5003",
        }.get(biller_name)
    if not base:
        raise ValueError(f"No settlement URL configured for {biller_name}")
    return f"{base.rstrip('/')}/settlement?date={file_day.isoformat()}"


def handle_request(body: str, session_factory=SessionLocal, http_get=requests.get, broker=None):
    payload = json.loads(body)
    biller_name = payload["biller_name"]
    file_day = date.fromisoformat(payload["file_day"])
    url = payload.get("settlement_url") or settlement_url(biller_name, file_day)
    response = http_get(url, timeout=15)
    response.raise_for_status()
    session = session_factory()
    try:
        ReconciliationService(session).run(
            biller_name,
            file_day,
            response.text,
            bool(payload.get("apply")),
            broker=broker,
        )
    finally:
        session.close()


def main():
    logging.basicConfig(level=logging.INFO)
    broker = RabbitMQBroker(os.environ["RABBITMQ_URL"])

    def on_message(body):
        try:
            handle_request(body, broker=broker)
        except Exception as exc:
            logger.exception("Reconciliation request failed")
            broker.publish(FAILURE_QUEUE, json.dumps({"request": body, "error": str(exc)}))

    broker.subscribe(REQUEST_QUEUE, on_message)
    broker.run_forever()


if __name__ == "__main__":
    main()
