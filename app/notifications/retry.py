from dataclasses import dataclass

DELIVERED = "delivered"
UNDELIVERED = "undelivered"


@dataclass
class SendResult:
    status: str
    attempts: int


def send_with_retry(send, message, max_retries=3):
    total_attempts = max_retries + 1  # the first try plus the retries
    for attempt in range(1, total_attempts + 1):
        try:
            send(message)
        except Exception:
            continue
        return SendResult(DELIVERED, attempt)
    return SendResult(UNDELIVERED, total_attempts)