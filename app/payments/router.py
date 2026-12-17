import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.catalog.service import AmountOutOfRangeError, CatalogService, ServiceNotFoundError
from app.deps import get_db
from app.ledger.service import InsufficientFundsError
from app.payments import schemas
from app.payments.fraud import FraudRejectedError
from app.payments.service import (
    IdempotencyConflictError,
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
