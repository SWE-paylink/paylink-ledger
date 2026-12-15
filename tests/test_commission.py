"""Tests for the Person 3 agent commission calculation."""

from decimal import Decimal

import pytest

from app.fees.commission import AgentCommissionCalculator, calculate_agent_commission


def test_agent_receives_40_percent_of_service_fee() -> None:
    assert calculate_agent_commission(Decimal("2.50")) == Decimal("1.00")


def test_commission_is_calculated_from_fee_not_payment_amount() -> None:
    # The customer payment amount is not an input to commission calculation.
    assert calculate_agent_commission(Decimal("1.50")) == Decimal("0.60")


def test_commission_rounds_to_two_decimal_places() -> None:
    calculator = AgentCommissionCalculator()
    assert calculator.calculate(Decimal("2.51")) == Decimal("1.00")


def test_commission_can_use_an_explicit_decimal_rate() -> None:
    calculator = AgentCommissionCalculator(rate=Decimal("0.25"))
    assert calculator.calculate(Decimal("4.00")) == Decimal("1.00")


def test_float_is_rejected_for_money() -> None:
    with pytest.raises(TypeError, match="Decimal"):
        calculate_agent_commission(2.50)  # type: ignore[arg-type]


@pytest.mark.parametrize("fee", [Decimal("-0.01"), Decimal("NaN"), Decimal("Infinity")])
def test_invalid_service_fee_is_rejected(fee: Decimal) -> None:
    with pytest.raises(ValueError, match="finite and non-negative"):
        calculate_agent_commission(fee)


def test_invalid_commission_rate_is_rejected() -> None:
    with pytest.raises(ValueError, match="between 0 and 1"):
        AgentCommissionCalculator(rate=Decimal("1.10"))
