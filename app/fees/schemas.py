"""Request and response schemas for the fee/limit administration API."""

from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class FeeRuleInput(BaseModel):
    service_id: UUID
    calculation_type: Literal["FIXED", "PERCENTAGE", "TIERED"]
    fixed_amount: Decimal | None = None
    percentage: Decimal | None = None
    minimum_fee: Decimal | None = None
    tier_threshold: Decimal | None = None
    tier_lower_fee: Decimal | None = None
    tier_upper_fee: Decimal | None = None
    effective_from: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    effective_to: datetime | None = None
    actor_id: str = Field(min_length=1, max_length=100)
    reason: str = Field(min_length=1, max_length=255)


class FeeRuleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    fee_rule_id: UUID
    service_id: UUID
    calculation_type: str
    fixed_amount: Decimal | None
    percentage: Decimal | None
    minimum_fee: Decimal | None
    tier_threshold: Decimal | None
    tier_lower_fee: Decimal | None
    tier_upper_fee: Decimal | None
    effective_from: datetime
    effective_to: datetime | None


class PromotionInput(BaseModel):
    biller_id: UUID
    start_date: date
    end_date: date
    actor_id: str = Field(min_length=1, max_length=100)
    reason: str = Field(min_length=1, max_length=255)


class PromotionUpdateInput(BaseModel):
    start_date: date
    end_date: date
    status: Literal["ACTIVE", "INACTIVE"]
    actor_id: str = Field(min_length=1, max_length=100)
    reason: str = Field(min_length=1, max_length=255)


class PromotionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    promotion_id: UUID
    biller_id: UUID
    start_date: date
    end_date: date
    status: str


class LimitPolicyInput(BaseModel):
    min_payment: Decimal
    max_payment: Decimal
    basic_daily_limit: Decimal
    verified_daily_limit: Decimal
    effective_from: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    effective_to: datetime | None = None
    actor_id: str = Field(min_length=1, max_length=100)
    reason: str = Field(min_length=1, max_length=255)


class LimitPolicyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    policy_id: UUID
    min_payment: Decimal
    max_payment: Decimal
    basic_daily_limit: Decimal
    verified_daily_limit: Decimal
    effective_from: datetime
    effective_to: datetime | None
