import uuid
from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
Actor = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Reason = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Amount = Annotated[Decimal, Field(gt=0, max_digits=16, decimal_places=2)]


class FieldIn(BaseModel):
    field_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    field_type: Literal["TEXT", "NUMBER", "PHONE"]
    is_required: bool = True


class BillerCreate(BaseModel):
    name: Name
    actor_id: Actor


class BillerUpdate(BaseModel):
    name: Name
    status: Literal["ACTIVE", "DISABLED"] | None = None  # ACTIVE re-enables a disabled biller
    actor_id: Actor


class DisableRequest(BaseModel):
    actor_id: Actor
    reason: Reason


class ServiceCreate(BaseModel):
    biller_id: uuid.UUID
    name: Name
    min_amount: Amount
    max_amount: Amount
    fields: list[FieldIn] = []
    actor_id: Actor


class ServiceUpdate(BaseModel):
    name: Name | None = None
    min_amount: Amount | None = None
    max_amount: Amount | None = None
    actor_id: Actor

    @model_validator(mode="after")
    def _something_to_change(self):
        if self.name is None and self.min_amount is None and self.max_amount is None:
            raise ValueError("Send at least one of name, min_amount, max_amount")
        return self


class BillerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    biller_id: uuid.UUID
    name: str
    status: str
    created_at: datetime


class FieldResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    field_id: uuid.UUID
    field_name: str
    field_type: str
    is_required: bool


class ServiceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    service_id: uuid.UUID
    biller_id: uuid.UUID
    name: str
    min_amount: Decimal
    max_amount: Decimal
    status: str
    fields: list[FieldResponse]
