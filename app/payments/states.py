"""Payment lifecycle states and the transitions allowed by the project brief."""

from enum import StrEnum


class PaymentState(StrEnum):
    INITIATED = "Initiated"
    FUNDS_HELD = "FundsHeld"
    SENT_TO_BILLER = "SentToBiller"
    COMPLETED = "Completed"
    FAILED = "Failed"
    UNKNOWN = "Unknown"
    REJECTED = "Rejected"
    REFUNDED = "Refunded"


class InvalidPaymentTransition(ValueError):
    """Raised when a payment attempts an illegal lifecycle transition."""


ALLOWED_TRANSITIONS: dict[PaymentState, frozenset[PaymentState]] = {
    PaymentState.INITIATED: frozenset({PaymentState.FUNDS_HELD, PaymentState.REJECTED}),
    PaymentState.FUNDS_HELD: frozenset({PaymentState.SENT_TO_BILLER}),
    PaymentState.SENT_TO_BILLER: frozenset(
        {PaymentState.COMPLETED, PaymentState.FAILED, PaymentState.UNKNOWN}
    ),
    PaymentState.UNKNOWN: frozenset({PaymentState.COMPLETED, PaymentState.FAILED}),
    PaymentState.FAILED: frozenset({PaymentState.REFUNDED}),
    PaymentState.COMPLETED: frozenset(),
    PaymentState.REJECTED: frozenset(),
    PaymentState.REFUNDED: frozenset(),
}


def transition(current: PaymentState, target: PaymentState) -> PaymentState:
    """Return the target state only when the lifecycle permits the transition."""
    if target not in ALLOWED_TRANSITIONS[current]:
        raise InvalidPaymentTransition(f"Cannot move payment from {current} to {target}")
    return target
