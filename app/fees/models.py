"""Database models for runtime-editable fees, promotions, limits and commissions."""

import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    Uuid,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base

Money = Numeric(18, 2)
Rate = Numeric(9, 6)

FIXED = "FIXED"
PERCENTAGE = "PERCENTAGE"
TIERED = "TIERED"
PROMOTION_ACTIVE = "ACTIVE"
PROMOTION_INACTIVE = "INACTIVE"
COMMISSION_PENDING = "PENDING"
COMMISSION_CREDITED = "CREDITED"


def _now() -> datetime:
    return datetime.now(timezone.utc)


class PaymentLimitPolicy(Base):
    """Effective-dated payment limits; accounts may reference a specific policy."""

    __tablename__ = "payment_limit_policies"
    __table_args__ = (
        CheckConstraint("min_payment > 0", name="ck_limit_policy_min_positive"),
        CheckConstraint("max_payment >= min_payment", name="ck_limit_policy_max_gte_min"),
        CheckConstraint(
            "verified_daily_limit >= basic_daily_limit",
            name="ck_limit_policy_verified_gte_basic",
        ),
        CheckConstraint(
            "effective_to IS NULL OR effective_to > effective_from",
            name="ck_limit_policy_effective_range",
        ),
        Index("ix_limit_policy_effective", "effective_from", "effective_to"),
    )

    policy_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    min_payment: Mapped[Decimal] = mapped_column(Money, nullable=False)
    max_payment: Mapped[Decimal] = mapped_column(Money, nullable=False)
    basic_daily_limit: Mapped[Decimal] = mapped_column(Money, nullable=False)
    verified_daily_limit: Mapped[Decimal] = mapped_column(Money, nullable=False)
    effective_from: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )
    effective_to: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    def daily_limit_for(self, verification_level: str) -> Decimal:
        """Return the daily limit for BASIC or VERIFIED accounts."""
        level = verification_level.strip().upper()
        if level == "BASIC":
            return self.basic_daily_limit
        if level == "VERIFIED":
            return self.verified_daily_limit
        raise ValueError(f"Unknown verification level: {verification_level}")


class FeeRule(Base):
    """Effective-dated service fee configuration for a Biller Catalog service."""

    __tablename__ = "fee_rules"
    __table_args__ = (
        CheckConstraint(
            "calculation_type IN ('FIXED', 'PERCENTAGE', 'TIERED')",
            name="ck_fee_rules_calculation_type",
        ),
        CheckConstraint(
            "fixed_amount IS NULL OR fixed_amount >= 0",
            name="ck_fee_rules_fixed_nonnegative",
        ),
        CheckConstraint(
            "percentage IS NULL OR (percentage >= 0 AND percentage <= 1)",
            name="ck_fee_rules_rate_range",
        ),
        CheckConstraint(
            "minimum_fee IS NULL OR minimum_fee >= 0",
            name="ck_fee_rules_minimum_nonnegative",
        ),
        CheckConstraint(
            "tier_threshold IS NULL OR tier_threshold > 0",
            name="ck_fee_rules_threshold_positive",
        ),
        CheckConstraint(
            "tier_lower_fee IS NULL OR tier_lower_fee >= 0",
            name="ck_fee_rules_lower_nonnegative",
        ),
        CheckConstraint(
            "tier_upper_fee IS NULL OR tier_upper_fee >= 0",
            name="ck_fee_rules_upper_nonnegative",
        ),
        CheckConstraint(
            "effective_to IS NULL OR effective_to > effective_from",
            name="ck_fee_rules_effective_range",
        ),
        Index("ix_fee_rules_service_effective", "service_id", "effective_from"),
    )

    fee_rule_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    service_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("biller_services.service_id"), nullable=False
    )
    calculation_type: Mapped[str] = mapped_column(String(20), nullable=False)
    fixed_amount: Mapped[Decimal | None] = mapped_column(Money, nullable=True)
    percentage: Mapped[Decimal | None] = mapped_column(Rate, nullable=True)
    minimum_fee: Mapped[Decimal | None] = mapped_column(Money, nullable=True)
    tier_threshold: Mapped[Decimal | None] = mapped_column(Money, nullable=True)
    tier_lower_fee: Mapped[Decimal | None] = mapped_column(Money, nullable=True)
    tier_upper_fee: Mapped[Decimal | None] = mapped_column(Money, nullable=True)
    effective_from: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )
    effective_to: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Promotion(Base):
    """A biller-specific, date-bounded fee waiver."""

    __tablename__ = "promotions"
    __table_args__ = (
        CheckConstraint("end_date >= start_date", name="ck_promotions_date_range"),
        CheckConstraint("status IN ('ACTIVE', 'INACTIVE')", name="ck_promotions_status"),
        Index("ix_promotions_biller_dates", "biller_id", "start_date", "end_date"),
    )

    promotion_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    biller_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("billers.biller_id"), nullable=False
    )
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default=PROMOTION_ACTIVE)


class Commission(Base):
    """One agent commission per qualifying payment.

    payment_id has a unique constraint now; add its FK when Person 2's payments
    table is merged. Agent FK is available in the current repository.
    """

    __tablename__ = "commissions"
    __table_args__ = (
        CheckConstraint("amount >= 0", name="ck_commissions_amount_nonnegative"),
        CheckConstraint("rate >= 0 AND rate <= 1", name="ck_commissions_rate_range"),
        CheckConstraint("status IN ('PENDING', 'CREDITED')", name="ck_commissions_status"),
        UniqueConstraint("payment_id", name="uq_commissions_payment_id"),
    )

    commission_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    payment_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    agent_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("agents.agent_id"), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Money, nullable=False)
    rate: Mapped[Decimal] = mapped_column(Rate, nullable=False, default=Decimal("0.400000"))
    status: Mapped[str] = mapped_column(String(20), nullable=False, default=COMMISSION_PENDING)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )
