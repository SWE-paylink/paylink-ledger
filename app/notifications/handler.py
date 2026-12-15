from app.events.payment_events import (
    PaymentCompleted,
    PaymentFailed,
    event_from_json,
)
from app.notifications.retry import send_with_retry


def build_message(event):
    if isinstance(event, PaymentCompleted):
        return f"Your payment of {event.total} EGP was completed."
    if isinstance(event, PaymentFailed):
        return f"Your payment failed: {event.reason}"
    return None


def handle_payment_event(body, channels, on_results=None):
    event = event_from_json(body)
    message = build_message(event)
    if message is None:
        return {}
    results = {}
    for name, send in channels.items():
        results[name] = send_with_retry(
            lambda text, send=send: send(event.customer_id, text), message
        )
    if on_results is not None:
        on_results(event.payment_id, message, results)
    return results