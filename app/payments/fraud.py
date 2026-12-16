"""Fraud checks implemented as a Chain of Responsibility."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import func, select

from app.accounts.models import Account
from app.fees.service import PaymentLimitPolicyService
from app.payments.models import Payment
from app.payments.states import PaymentState


class FraudRejectedError(Exception):
    """A fraud check refused the payment."""


@dataclass(frozen=True)
class FraudContext:
    payment: Payment
    account: Account
    now: datetime


class FraudCheck(ABC):
    def __init__(self, next_check: "FraudCheck | None" = None):
        self.next_check = next_check

    def check(self, context: FraudContext) -> None:
        self._check(context)
        if self.next_check is not None:
            self.next_check.check(context)

    @abstractmethod
    def _check(self, context: FraudContext) -> None:
        raise NotImplementedError


class BlockedAccountCheck(FraudCheck):
    def _check(self, context: FraudContext) -> None:
        now = context.now
        if now.tzinfo is None:
            now = now.replace(tzinfo=timezone.utc)
        if context.account.is_blocked(now):
            raise FraudRejectedError("Account is blocked")


class PaymentLimitCheck(FraudCheck):
    """Reject payments outside the active account policy."""

    def __init__(self, session, next_check=None):
        super().__init__(next_check)
        self.session = session

    def _check(self, context: FraudContext) -> None:
        policy = PaymentLimitPolicyService(self.session).for_account(
            context.account, now=context.now
        )
        amount = Decimal(context.payment.bill_amount)
        if amount < policy.min_payment or amount > policy.max_payment:
            raise FraudRejectedError(
                f"Payment amount must be between {policy.min_payment} and {policy.max_payment}"
            )

        start = context.now.replace(hour=0, minute=0, second=0, microsecond=0)
        end = start + timedelta(days=1)
        paid_today = self.session.scalar(
            select(func.coalesce(func.sum(Payment.total_amount), 0)).where(
                Payment.wallet_id == context.payment.wallet_id,
                Payment.status == PaymentState.COMPLETED.value,
                Payment.created_at >= start,
                Payment.created_at < end,
                Payment.payment_id != context.payment.payment_id,
            )
        )
        daily_limit = policy.daily_limit_for(context.account.verification_level)
        if Decimal(paid_today or 0) + Decimal(context.payment.total_amount) > daily_limit:
            raise FraudRejectedError(f"Daily payment limit of {daily_limit} would be exceeded")


class VelocityCheck(FraudCheck):
    """Reject the sixth payment in a rolling 60-second window and block 10 minutes."""

    def __init__(self, session, next_check=None):
        super().__init__(next_check)
        self.session = session

    def _check(self, context: FraudContext) -> None:
        window_start = context.now - timedelta(seconds=60)
        recent_count = self.session.scalar(
            select(func.count(Payment.payment_id)).where(
                Payment.wallet_id == context.payment.wallet_id,
                Payment.created_at >= window_start,
                Payment.created_at <= context.now,
            )
        ) or 0
        if recent_count > 5:
            blocked_until = context.now + timedelta(minutes=10)
            context.account.status = "BLOCKED"
            context.account.blocked_until = blocked_until
            self.session.commit()
            raise FraudRejectedError("Too many payments in 60 seconds; account blocked for 10 minutes")
