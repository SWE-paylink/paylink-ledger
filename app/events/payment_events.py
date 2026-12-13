import json
from dataclasses import dataclass, fields
from datetime import datetime
from decimal import Decimal

@dataclass(frozen=True)
class PaymentCompleted:
    payment_id: str
    customer_id: str
    amount: Decimal
    fee: Decimal
    total: Decimal
    timestamp: datetime


@dataclass(frozen=True)
class PaymentFailed:
    payment_id: str
    customer_id: str
    reason: str
    timestamp: datetime


@dataclass(frozen=True)
class PaymentUnknown:
    payment_id: str
    customer_id: str
    reference: str
    reason: str
    timestamp: datetime


EVENT_TYPES = {
    "PaymentCompleted": PaymentCompleted,
    "PaymentFailed": PaymentFailed,
    "PaymentUnknown": PaymentUnknown,
}


def _encode(value):
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, datetime):
        return value.isoformat()
    return value


def _decode(value, field_type):
    if field_type is Decimal:
        return Decimal(value)
    if field_type is datetime:
        return datetime.fromisoformat(value)
    return value


def event_to_json(event):
    data = {"event_type": type(event).__name__}
    for field in fields(event):
        data[field.name] = _encode(getattr(event, field.name))
    return json.dumps(data)


def event_from_json(text):
    data = json.loads(text)
    event_type = data.pop("event_type", None)
    if event_type not in EVENT_TYPES:
        raise ValueError(f"Unknown event type: {event_type}")
    cls = EVENT_TYPES[event_type]
    values = {f.name: _decode(data[f.name], f.type) for f in fields(cls)}
    return cls(**values)