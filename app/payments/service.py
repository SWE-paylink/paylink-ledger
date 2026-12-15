"""Payment creation and idempotency rules."""

import uuid
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ledger.models import Hold
from app.ledger.service import LedgerService
from app.biller_integration.interfaces.biller_adapter import BillerAdapter
from app.biller_integration.schemas.biller_responses import BillerStatus
from app.accounts.models import Wallet
from app.events.broker import Broker
from app.events.payment_events import PaymentCompleted, PaymentFailed, PaymentUnknown
from app.events.publisher import publish_event
from app.payments.models import Payment, PaymentStatusHistory
from app.payments.states import InvalidPaymentTransition, PaymentState, transition


class PaymentError(Exception):
    """Base error for payment business rules."""


class IdempotencyConflictError(PaymentError):
    """The same key was reused for a different payment request."""


class PaymentNotFoundError(PaymentError):
    pass


class PaymentService:
    def __init__(self, session: Session):
        self.session = session

    def get_payment(self, payment_id: uuid.UUID) -> Payment:
        payment = self.session.get(Payment, payment_id)
        if payment is None:
            raise PaymentNotFoundError(str(payment_id))
        return payment

    def create_payment(
        self,
        *,
        reference: str,
        idempotency_key: str,
        wallet_id: uuid.UUID,
        service_id: uuid.UUID,
        bill_amount: Decimal,
        fee_amount: Decimal = Decimal("0.00"),
    ) -> Payment:
        """Create one payment, or return its original record on a safe retry."""
        existing = self.session.scalar(
            select(Payment).where(Payment.idempotency_key == idempotency_key)
        )
        if existing is not None:
            same_request = (
                existing.wallet_id == wallet_id
                and existing.service_id == service_id
                and existing.bill_amount == bill_amount
                and existing.fee_amount == fee_amount
            )
            if not same_request:
                raise IdempotencyConflictError(
                    "Idempotency key was already used for a different payment"
                )
            return existing

        payment = Payment(
            reference=reference,
            idempotency_key=idempotency_key,
            wallet_id=wallet_id,
            service_id=service_id,
            bill_amount=bill_amount,
            fee_amount=fee_amount,
            total_amount=bill_amount + fee_amount,
            status=PaymentState.INITIATED.value,
        )
        self.session.add(payment)
        self.session.flush()
        self.session.add(
            PaymentStatusHistory(
                payment_id=payment.payment_id,
                previous_status=None,
                new_status=PaymentState.INITIATED.value,
                reason="Payment created",
            )
        )
        self.session.commit()
        self.session.refresh(payment)
        return payment

    def transition_payment(
        self, payment_id: uuid.UUID, target: PaymentState, reason: str | None = None
    ) -> Payment:
        """Move a payment through the allowed lifecycle and record the change."""
        payment = self.session.get(Payment, payment_id)
        if payment is None:
            raise PaymentNotFoundError(str(payment_id))

        current = PaymentState(payment.status)
        try:
            transition(current, target)
        except InvalidPaymentTransition:
            raise

        payment.status = target.value
        if target in {PaymentState.FAILED, PaymentState.UNKNOWN}:
            payment.failure_reason = reason
        self.session.add(
            PaymentStatusHistory(
                payment_id=payment.payment_id,
                previous_status=current.value,
                new_status=target.value,
                reason=reason,
            )
        )
        self.session.commit()
        self.session.refresh(payment)
        return payment

    def hold_payment(self, payment_id: uuid.UUID, actor_id: str = "payments") -> Hold:
        """Reserve the payment total, then move the payment to FundsHeld."""
        payment = self.session.get(Payment, payment_id)
        if payment is None:
            raise PaymentNotFoundError(str(payment_id))
        if PaymentState(payment.status) is not PaymentState.INITIATED:
            raise InvalidPaymentTransition(
                f"Cannot hold funds for payment in state {payment.status}"
            )

        hold = LedgerService(self.session).hold(
            payment.wallet_id,
            payment.total_amount,
            payment.payment_id,
            actor_id=actor_id,
        )
        self.transition_payment(payment.payment_id, PaymentState.FUNDS_HELD, "Funds reserved")
        return hold

    def process_with_biller(
        self,
        payment_id: uuid.UUID,
        adapter: BillerAdapter,
        payment_data: dict,
        actor_id: str = "payments",
        broker: Broker | None = None,
    ) -> Payment:
        """Send held payment to a biller and settle or preserve its hold."""
        payment = self.session.get(Payment, payment_id)
        if payment is None:
            raise PaymentNotFoundError(str(payment_id))
        if PaymentState(payment.status) is not PaymentState.FUNDS_HELD:
            raise InvalidPaymentTransition(
                f"Cannot send payment in state {payment.status} to biller"
            )

        hold = self.session.scalar(select(Hold).where(Hold.payment_id == payment.payment_id))
        if hold is None:
            raise PaymentError("Payment has no wallet hold")

        self.transition_payment(payment.payment_id, PaymentState.SENT_TO_BILLER, "Sent to biller")
        response = adapter.pay(
            {
                "payment_id": str(payment.payment_id),
                "reference": payment.reference,
                "amount": str(payment.total_amount),
                **payment_data,
            }
        )

        ledger = LedgerService(self.session)
        customer_id = str(self.session.get(Wallet, payment.wallet_id).account.customer_id)
        if response.status is BillerStatus.SUCCESS:
            ledger.charge(hold.hold_id, actor_id=actor_id)
            result = self.transition_payment(
                payment.payment_id, PaymentState.COMPLETED, response.message
            )
            if broker is not None:
                publish_event(
                    PaymentCompleted(
                        str(result.payment_id),
                        customer_id,
                        result.bill_amount,
                        result.fee_amount,
                        result.total_amount,
                        result.updated_at,
                    ),
                    broker,
                )
            return result
        if response.status is BillerStatus.PENDING:
            result = self.transition_payment(
                payment.payment_id, PaymentState.UNKNOWN, response.message
            )
            if broker is not None:
                publish_event(
                    PaymentUnknown(
                        str(result.payment_id),
                        customer_id,
                        result.reference,
                        response.message,
                        result.updated_at,
                    ),
                    broker,
                )
            return result

        ledger.release(hold.hold_id, actor_id=actor_id, reason=response.message)
        result = self.transition_payment(payment.payment_id, PaymentState.FAILED, response.message)
        if broker is not None:
            publish_event(
                PaymentFailed(
                    str(result.payment_id), customer_id, response.message, result.updated_at
                ),
                broker,
            )
        return result
