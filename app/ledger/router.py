import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.deps import get_db
from app.ledger import schemas
from app.ledger.models import TOP_UP_FAILED
from app.ledger.service import (
    AgentNotFoundError,
    InvalidAmountError,
    InvalidTopUpError,
    LedgerService,
    WalletNotFoundError,
)

router = APIRouter(prefix="/api", tags=["ledger"])


def _run(action):
    """Translate domain errors into HTTP errors."""
    try:
        return action()
    except WalletNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Wallet not found") from None
    except AgentNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Agent not found") from None
    except (InvalidAmountError, InvalidTopUpError) as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc)) from None


@router.get("/wallets/{wallet_id}/balance", response_model=schemas.BalanceResponse)
def get_balance(wallet_id: uuid.UUID, db: Session = Depends(get_db)):
    balance = _run(lambda: LedgerService(db).balance(wallet_id))
    return schemas.BalanceResponse(
        wallet_id=balance.wallet_id, available=balance.available, held=balance.held
    )


@router.get("/wallets/{wallet_id}/history", response_model=list[schemas.LedgerEntryResponse])
def get_history(
    wallet_id: uuid.UUID,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    return _run(lambda: LedgerService(db).history(wallet_id, limit, offset))


@router.post(
    "/wallets/{wallet_id}/top-up",
    response_model=schemas.TopUpResponse,
    status_code=status.HTTP_201_CREATED,
)
def top_up(wallet_id: uuid.UUID, body: schemas.TopUpRequest, db: Session = Depends(get_db)):
    result = _run(
        lambda: LedgerService(db).top_up(
            wallet_id, body.amount, body.method, body.card_token, body.agent_id
        )
    )
    response = schemas.TopUpResponse.model_validate(result)
    if result.status == TOP_UP_FAILED:  # declined card: attempt is recorded, balance unchanged
        return JSONResponse(
            status_code=status.HTTP_402_PAYMENT_REQUIRED, content=response.model_dump(mode="json")
        )
    return response
