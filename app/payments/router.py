import os
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.accounts.models import Wallet
from app.biller_integration.adapters.topupnet_adapter import TopUpNetAdapter
from app.biller_integration.callback_idempotency import (
    InvalidTopUpNetCallback,
    process_topupnet_callback_once,
)
from app.biller_integration.schemas.biller_responses import BillerStatus
from app.catalog.service import AmountOutOfRangeError, CatalogService, ServiceNotFoundError
from app.deps import get_db
from app.events.payment_events import PaymentCompleted, PaymentFailed
from app.events.publisher import publish_event
from app.ledger.models import Hold
from app.ledger.service import InsufficientFundsError, LedgerService
from app.payments import schemas
from app.payments.fraud import FraudRejectedError
from app.payments.service import (
    IdempotencyConflictError,
    PaymentError,
    PaymentNotFoundError,
    PaymentService,
)
from app.payments.states import InvalidPaymentTransition, PaymentState

router = APIRouter(prefix="/api/payments", tags=["payments"])


def _payment_or_404(payment_id: uuid.UUID, db: Session):
    try:
        return PaymentService(db).get_payment(payment_id)
    except PaymentNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Payment not found") from None


@router.post("", response_model=schemas.PaymentResponse, status_code=status.HTTP_201_CREATED)
def create_payment(body: schemas.PaymentCreateRequest, db: Session = Depends(get_db)):
    try:
        CatalogService(db).validate_amount(body.service_id, body.bill_amount)
        service = PaymentService(db)
        payment = service.create_payment(
            reference=body.reference,
            idempotency_key=body.idempotency_key,
            wallet_id=body.wallet_id,
            service_id=body.service_id,
            bill_amount=body.bill_amount,
            fee_amount=body.fee_amount,
            customer_inputs=body.customer_inputs,
        )
        if payment.status == PaymentState.INITIATED.value:
            service.run_fraud_checks(payment.payment_id)
            service.hold_payment(payment.payment_id)
        return payment
    except ServiceNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Service not found") from None
    except AmountOutOfRangeError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc)) from None
    except InsufficientFundsError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from None
    except IdempotencyConflictError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from None
    except InvalidPaymentTransition as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from None
    except FraudRejectedError as exc:
        if payment.status == PaymentState.INITIATED.value:
            service.transition_payment(payment.payment_id, PaymentState.REJECTED, str(exc))
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from None


@router.get("/reference/{reference}", response_model=schemas.PaymentResponse)
def get_payment_by_reference(reference: str, db: Session = Depends(get_db)):
    try:
        return PaymentService(db).get_by_reference(reference)
    except PaymentNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Payment not found") from None


@router.get("/{payment_id}", response_model=schemas.PaymentResponse)
def get_payment(payment_id: uuid.UUID, db: Session = Depends(get_db)):
    return _payment_or_404(payment_id, db)


@router.post(
    "/topupnet/callback",
    response_model=schemas.TopUpNetCallbackResponse,
)
def topupnet_callback(body: dict, request: Request, db: Session = Depends(get_db)):
    """Apply one terminal TopUpNet callback and settle its hold at most once."""
    try:
        response = TopUpNetAdapter("").process_callback(body)
        if response.status not in (BillerStatus.SUCCESS, BillerStatus.FAILURE):
            raise InvalidTopUpNetCallback("TopUpNet callback must be terminal")

        payment = PaymentService(db).get_by_reference(response.paylink_reference or "")
        wallet = db.get(Wallet, payment.wallet_id)
        customer = wallet.account if wallet is not None else None
        if customer is None:
            raise PaymentError("TopUpNet payment is missing its customer")

        def apply_result(callback) -> None:
            current = PaymentService(db).get_payment(payment.payment_id)
            if current.status not in {
                PaymentState.SENT_TO_BILLER.value,
                PaymentState.UNKNOWN.value,
            }:
                raise InvalidPaymentTransition(
                    f"Cannot apply TopUpNet callback to payment in state {current.status}"
                )
            hold = db.scalar(select(Hold).where(Hold.payment_id == current.payment_id))
            if hold is None:
                raise PaymentError("TopUpNet payment is missing its wallet hold")
            ledger = LedgerService(db)
            service = PaymentService(db)
            if callback.status is BillerStatus.SUCCESS:
                ledger.charge_in_transaction(
                    hold.hold_id, "topupnet-callback", callback.message
                )
                service.transition_payment_in_transaction(
                    current.payment_id, PaymentState.COMPLETED, callback.message
                )
            else:
                ledger.release_in_transaction(
                    hold.hold_id, "topupnet-callback", callback.message
                )
                service.transition_payment_in_transaction(
                    current.payment_id, PaymentState.FAILED, callback.message
                )

        processed = process_topupnet_callback_once(db, response, apply_result)
        payment = PaymentService(db).get_by_reference(response.paylink_reference or "")
        if processed:
            broker = getattr(request.app.state, "payment_broker", None)
            if broker is None and os.getenv("RABBITMQ_URL"):
                from app.events.rabbitmq_broker import RabbitMQBroker

                broker = RabbitMQBroker(os.environ["RABBITMQ_URL"])
            if broker is not None:
                if response.status is BillerStatus.SUCCESS:
                    publish_event(
                        PaymentCompleted(
                            str(payment.payment_id),
                            str(customer.customer_id),
                            payment.bill_amount,
                            payment.fee_amount,
                            payment.total_amount,
                            payment.updated_at,
                        ),
                        broker,
                    )
                else:
                    publish_event(
                        PaymentFailed(
                            str(payment.payment_id),
                            str(customer.customer_id),
                            response.message,
                            payment.updated_at,
                        ),
                        broker,
                    )
        return {"processed": processed, "payment": payment}
    except InvalidTopUpNetCallback as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc)) from None
    except PaymentNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Payment not found") from None
    except (PaymentError, InvalidPaymentTransition) as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from None
