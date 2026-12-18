import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class PaymentCreateRequest(BaseModel):
    reference: str = Field(min_length=1, max_length=100)
    idempotency_key: str = Field(min_length=1, max_length=150)
    wallet_id: uuid.UUID
    service_id: uuid.UUID
    bill_amount: Decimal = Field(gt=0, max_digits=16, decimal_places=2)
    fee_amount: Decimal = Field(default=Decimal("0.00"), ge=0, max_digits=16, decimal_places=2)
    customer_inputs: dict[str, str] = {}


class PaymentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    payment_id: uuid.UUID
    reference: str
    idempotency_key: str
    wallet_id: uuid.UUID
    service_id: uuid.UUID
    bill_amount: Decimal
    fee_amount: Decimal
    total_amount: Decimal
    status: str
    failure_reason: str | None
    created_at: datetime
    updated_at: datetime


class TopUpNetCallbackResponse(BaseModel):
    processed: bool
    payment: PaymentResponse
