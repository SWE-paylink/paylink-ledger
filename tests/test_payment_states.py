import pytest

from app.payments.states import InvalidPaymentTransition, PaymentState, transition


def test_payment_can_follow_the_success_path():
    state = PaymentState.INITIATED
    state = transition(state, PaymentState.FUNDS_HELD)
    state = transition(state, PaymentState.SENT_TO_BILLER)
    state = transition(state, PaymentState.COMPLETED)

    assert state is PaymentState.COMPLETED


def test_payment_can_become_unknown_after_biller_timeout():
    state = transition(PaymentState.SENT_TO_BILLER, PaymentState.UNKNOWN)

    assert state is PaymentState.UNKNOWN


def test_invalid_transition_is_rejected():
    with pytest.raises(InvalidPaymentTransition):
        transition(PaymentState.COMPLETED, PaymentState.FUNDS_HELD)


def test_unknown_can_later_complete_or_fail():
    assert transition(PaymentState.UNKNOWN, PaymentState.COMPLETED) is PaymentState.COMPLETED
    assert transition(PaymentState.UNKNOWN, PaymentState.FAILED) is PaymentState.FAILED
