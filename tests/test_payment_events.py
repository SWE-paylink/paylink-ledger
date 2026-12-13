import json
from datetime import datetime, timezone
from decimal import Decimal

import pytest

from app.events.payment_events import (
    PaymentCompleted,
    PaymentFailed,
    PaymentUnknown,
    event_from_json,
    event_to_json,
)

NOW = datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc)


def test_completed_event_survives_json_round_trip():
    event = PaymentCompleted(
        "p1", "c1", Decimal("350.00"), Decimal("2.50"), Decimal("352.50"), NOW
    )
    assert event_from_json(event_to_json(event)) == event


def test_failed_event_survives_json_round_trip():
    event = PaymentFailed("p2", "c1", "AquaCo refused the payment", NOW)
    assert event_from_json(event_to_json(event)) == event


def test_unknown_event_survives_json_round_trip():
    event = PaymentUnknown("p3", "c1", "REF-1", "biller timeout", NOW)
    assert event_from_json(event_to_json(event)) == event


def test_money_is_sent_as_exact_text_not_float():
    event = PaymentCompleted(
        "p1", "c1", Decimal("350.00"), Decimal("2.50"), Decimal("352.50"), NOW
    )
    data = json.loads(event_to_json(event))
    assert data["amount"] == "350.00"
    assert data["fee"] == "2.50"
    assert data["total"] == "352.50"


def test_json_says_which_event_it_is():
    event = PaymentFailed("p2", "c1", "refused", NOW)
    data = json.loads(event_to_json(event))
    assert data["event_type"] == "PaymentFailed"


def test_unknown_event_type_is_rejected():
    with pytest.raises(ValueError):
        event_from_json('{"event_type": "SomethingElse"}')