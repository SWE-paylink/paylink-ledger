import uuid
from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

Amount = Annotated[Decimal, Field(gt=0, max_digits=16, decimal_places=2)]


class TopUpRequest(BaseModel):
    amount: Amount
    method: Literal["CARD", "CASH"]
    card_token: str | None = Field(default=None, max_length=100)  # CARD: simulated gateway token
    agent_id: uuid.UUID | None = None  # CASH: the agent who took the cash


class TopUpResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    top_up_id: uuid.UUID
    wallet_id: uuid.UUID
    amount: Decimal
    method: str
    status: str
    failure_reason: str | None
    agent_id: uuid.UUID | None
    created_at: datetime


class BalanceResponse(BaseModel):
    wallet_id: uuid.UUID
    currency: str = "EGP"
    available: Decimal
    held: Decimal


class LedgerEntryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    entry_id: uuid.UUID
    entry_type: str
    balance_type: str
    amount: Decimal
    description: str
    payment_id: uuid.UUID | None
    top_up_id: uuid.UUID | None
    created_at: datetime


class RefundRequestCreate(BaseModel):
    amount: Amount
    reason: str = Field(min_length=1, max_length=255)
    requested_by: str = Field(min_length=1, max_length=100)


class RefundApprove(BaseModel):
    decided_by: str = Field(min_length=1, max_length=100)


class RefundReject(BaseModel):
    decided_by: str = Field(min_length=1, max_length=100)
    reason: str = Field(min_length=1, max_length=255)


class RefundRequestResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    refund_id: uuid.UUID
    payment_id: uuid.UUID
    wallet_id: uuid.UUID
    amount: Decimal
    reason: str
    status: str
    requested_by: str
    decided_by: str | None
    decision_reason: str | None
    created_at: datetime
    decided_at: datetime | None
