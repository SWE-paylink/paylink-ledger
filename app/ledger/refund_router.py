import uuid
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.deps import get_db
from app.ledger import schemas
from app.ledger.refunds import (
    InvalidRefundRequestStateError,
    RefundRequestNotFoundError,
    RefundRequestService,
)
from app.ledger.service import HoldNotFoundError, InvalidAmountError, RefundError

router = APIRouter(prefix="/api", tags=["refunds"])


def _run(action):
    """Translate domain errors into HTTP errors."""
    try:
        return action()
    except (HoldNotFoundError, RefundRequestNotFoundError):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Payment or refund request not found") from None
    except InvalidAmountError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc)) from None
    except (RefundError, InvalidRefundRequestStateError) as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from None


@router.post(
    "/payments/{payment_id}/refund-requests",
    response_model=schemas.RefundRequestResponse,
    status_code=status.HTTP_201_CREATED,
)
def request_refund(
    payment_id: uuid.UUID, body: schemas.RefundRequestCreate, db: Session = Depends(get_db)
):
    return _run(
        lambda: RefundRequestService(db).request(
            payment_id, body.amount, body.reason, body.requested_by
        )
    )


@router.get("/refund-requests", response_model=list[schemas.RefundRequestResponse])
def list_refund_requests(
    status_filter: Literal["PENDING", "APPROVED", "REJECTED"] | None = Query(None, alias="status"),
    db: Session = Depends(get_db),
):
    return RefundRequestService(db).list(status_filter)


@router.post("/refund-requests/{refund_id}/approve", response_model=schemas.RefundRequestResponse)
def approve_refund(refund_id: uuid.UUID, body: schemas.RefundApprove, db: Session = Depends(get_db)):
    return _run(lambda: RefundRequestService(db).approve(refund_id, body.decided_by))


@router.post("/refund-requests/{refund_id}/reject", response_model=schemas.RefundRequestResponse)
def reject_refund(refund_id: uuid.UUID, body: schemas.RefundReject, db: Session = Depends(get_db)):
    return _run(lambda: RefundRequestService(db).reject(refund_id, body.decided_by, body.reason))
