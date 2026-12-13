"""Agent commission calculation for successful PayLink payments.

This module calculates the commission amount only. Crediting an agent's wallet
must happen in the payment-completion transaction through the Ledger module.
"""

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP


CENT = Decimal("0.01")
ZERO = Decimal("0.00")
DEFAULT_AGENT_COMMISSION_RATE = Decimal("0.40")


@dataclass(frozen=True)
class AgentCommissionCalculator:
    """Calculate an agent's share of the PayLink service fee."""

    rate: Decimal = DEFAULT_AGENT_COMMISSION_RATE

    def __post_init__(self) -> None:
        if not isinstance(self.rate, Decimal):
            raise TypeError("commission rate must be a Decimal")
        if not self.rate.is_finite() or not ZERO <= self.rate <= Decimal("1.00"):
            raise ValueError("commission rate must be between 0 and 1")

    def calculate(self, service_fee: Decimal) -> Decimal:
        """Return 40% (or the configured rate) of a service fee, rounded to cents."""
        if not isinstance(service_fee, Decimal):
            raise TypeError("service_fee must be a Decimal; do not use float for money")
        if not service_fee.is_finite() or service_fee < ZERO:
            raise ValueError("service_fee must be finite and non-negative")

        return (service_fee * self.rate).quantize(CENT, rounding=ROUND_HALF_UP)


def calculate_agent_commission(service_fee: Decimal) -> Decimal:
    """Convenience function using the required 40% commission rate."""
    return AgentCommissionCalculator().calculate(service_fee)
