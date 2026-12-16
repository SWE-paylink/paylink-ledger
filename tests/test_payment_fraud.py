from datetime import datetime, timedelta, timezone
from decimal import Decimal
import uuid

import pytest

from app.accounts.service import AccountService
from app.fees.models import PaymentLimitPolicy
from app.payments.fraud import (
    BlockedAccountCheck,
    FraudContext,
    FraudRejectedError,
    PaymentLimitCheck,
    VelocityCheck,
)
from app.payments.states import PaymentState
from app.payments.models import Payment


def _payment(wallet_id):
    return Payment(
        reference="PAY-FRAUD-1",
        idempotency_key="IDEM-FRAUD-1",
        wallet_id=wallet_id,
        service_id=uuid.uuid4(),
        bill_amount=Decimal("100.00"),
        fee_amount=Decimal("2.50"),
        total_amount=Decimal("102.50"),
    )


def test_blocked_account_is_rejected(session):
    account = AccountService(session).register("Blocked User", "01000000003")
    account.status = "BLOCKED"
    account.blocked_until = datetime.now(timezone.utc) + timedelta(minutes=10)
    payment = _payment(account.wallet.wallet_id)

    with pytest.raises(FraudRejectedError, match="Account is blocked"):
        BlockedAccountCheck().check(
            FraudContext(payment, account, datetime.now(timezone.utc))
        )


def test_active_account_passes_block_check(session):
    account = AccountService(session).register("Active User", "01000000004")

    BlockedAccountCheck().check(
        FraudContext(_payment(account.wallet.wallet_id), account, datetime.now(timezone.utc))
    )


def _policy(session, account, daily="500.00"):
    policy = PaymentLimitPolicy(
        min_payment=Decimal("5.00"),
        max_payment=Decimal("10000.00"),
        basic_daily_limit=Decimal(daily),
        verified_daily_limit=Decimal(daily),
        effective_from=datetime.now(timezone.utc) - timedelta(minutes=1),
    )
    session.add(policy)
    session.flush()
    account.policy_id = policy.policy_id
    session.commit()
    return policy


def test_daily_limit_rejects_when_completed_payments_exceed_policy(session):
    account = AccountService(session).register("Daily Limit User", "01000000005")
    _policy(session, account, "100.00")
    previous = _payment(account.wallet.wallet_id)
    previous.reference = "PAY-FRAUD-DAILY-OLD"
    previous.idempotency_key = "IDEM-FRAUD-DAILY-OLD"
    previous.total_amount = Decimal("90.00")
    previous.status = PaymentState.COMPLETED.value
    session.add(previous)
    session.flush()
    current = _payment(account.wallet.wallet_id)
    current.reference = "PAY-FRAUD-DAILY-CURRENT"
    current.idempotency_key = "IDEM-FRAUD-DAILY-CURRENT"
    session.add(current)
    session.flush()

    with pytest.raises(FraudRejectedError, match="Daily payment limit"):
        PaymentLimitCheck(session).check(
            FraudContext(current, account, datetime.now(timezone.utc))
        )


def test_sixth_recent_payment_blocks_account(session):
    account = AccountService(session).register("Velocity User", "01000000006")
    for index in range(6):
        payment = _payment(account.wallet.wallet_id)
        payment.reference = f"PAY-FRAUD-VEL-{index}"
        payment.idempotency_key = f"IDEM-FRAUD-VEL-{index}"
        session.add(payment)
    session.flush()
    current = list(session.query(Payment).filter_by(wallet_id=account.wallet.wallet_id))[-1]

    with pytest.raises(FraudRejectedError, match="Too many payments"):
        VelocityCheck(session).check(
            FraudContext(current, account, datetime.now(timezone.utc))
        )
    assert account.status == "BLOCKED"
