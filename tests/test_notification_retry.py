from app.notifications.retry import send_with_retry


class FakeProvider:
    """A pretend SMS provider that fails a set number of times, then works."""

    def __init__(self, failures_before_success: int):
        self.failures_left = failures_before_success
        self.calls = 0

    def send(self, message: str) -> None:
        self.calls += 1
        if self.failures_left > 0:
            self.failures_left -= 1
            raise ConnectionError("provider is down")


def test_delivered_on_first_attempt():
    provider = FakeProvider(failures_before_success=0)
    result = send_with_retry(provider.send, "Your payment is completed")
    assert result.status == "delivered"
    assert result.attempts == 1


def test_retries_until_it_succeeds():
    provider = FakeProvider(failures_before_success=2)
    result = send_with_retry(provider.send, "Your payment is completed")
    assert result.status == "delivered"
    assert result.attempts == 3
    assert provider.calls == 3


def test_marked_undelivered_after_three_retries():
    provider = FakeProvider(failures_before_success=100)
    result = send_with_retry(provider.send, "Your payment is completed")
    assert result.status == "undelivered"
    assert result.attempts == 4
    assert provider.calls == 4