from typing import Callable, Protocol


class Broker(Protocol):
    """What the rest of the code needs from a message broker."""

    def publish(self, queue: str, body: str) -> None: ...

    def subscribe(
        self,
        queue: str,
        callback: Callable[[str], None],
        dead_letter_queue: str | None = None,
    ) -> None: ...
