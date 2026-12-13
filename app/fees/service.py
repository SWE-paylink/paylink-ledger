"""Database-backed fee and limit configuration services."""

import uuid
from datetime import date, datetime, timezone
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import or_, select, update
from sqlalchemy.orm import Session

from app.accounts.models import Account, Agent
from app.catalog.models import Biller, BillerService
from app.audit.service import AuditService
from app.fees.commission import AgentCommissionCalculator
from app.fees.models import (
    COMMISSION_PENDING,
    FIXED,
    PERCENTAGE,
    PROMOTION_ACTIVE,
    TIERED,
    Commission,
    FeeRule,
    PaymentLimitPolicy,
    Promotion,
)

CENT = Decimal("0.01")
ZERO = Decimal("0.00")
DEFAULT_COMMISSION_RATE = Decimal("0.400000")


class FeeConfigurationError(Exception):
    """Base class for invalid or missing fee/limit configuration."""


class ConfigurationNotFoundError(FeeConfigurationError):
    pass


def _money(value: Decimal, field_name: str, *, allow_zero: bool = True) -> Decimal:
    if not isinstance(value, Decimal):
        raise TypeError(f"{field_name} must be a Decimal")
    if not value.is_finite() or value < ZERO or (not allow_zero and value == ZERO):
        requirement = "positive" if not allow_zero else "non-negative"
        raise ValueError(f"{field_name} must be finite and {requirement}")
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


class FeeConfigurationService:
    """Create and edit rules in PostgreSQL so changes are read without redeploying."""

    def __init__(self, session: Session):
        self.session = session
        self.audit = AuditService(session)

    def list_fee_rules(self) -> list[FeeRule]:
        return list(
            self.session.scalars(
                select(FeeRule).order_by(FeeRule.service_id, FeeRule.effective_from.desc())
            )
        )

    def list_promotions(self) -> list[Promotion]:
        return list(
            self.session.scalars(
                select(Promotion).order_by(Promotion.start_date.desc())
            )
        )

    def list_limit_policies(self) -> list[PaymentLimitPolicy]:
        return list(
            self.session.scalars(
                select(PaymentLimitPolicy).order_by(PaymentLimitPolicy.effective_from.desc())
            )
        )

    def create_fee_rule(
        self,
        *,
        service_id: uuid.UUID,
        calculation_type: str,
        actor_id: str,
        reason: str,
        effective_from: datetime | None = None,
        effective_to: datetime | None = None,
        fixed_amount: Decimal | None = None,
        percentage: Decimal | None = None,
        minimum_fee: Decimal | None = None,
        tier_threshold: Decimal | None = None,
        tier_lower_fee: Decimal | None = None,
        tier_upper_fee: Decimal | None = None,
    ) -> FeeRule:
        if self.session.get(BillerService, service_id) is None:
            raise ConfigurationNotFoundError(f"Biller service not found: {service_id}")
        rule_type = calculation_type.strip().upper()
        rule_start = effective_from or datetime.now(timezone.utc)
        if effective_to is not None and effective_to <= rule_start:
            raise ValueError("effective_to must be later than effective_from")
        self._validate_rule(
            rule_type,
            fixed_amount,
            percentage,
            minimum_fee,
            tier_threshold,
            tier_lower_fee,
            tier_upper_fee,
        )
        rule = FeeRule(
            service_id=service_id,
            calculation_type=rule_type,
            fixed_amount=fixed_amount,
            percentage=percentage,
            minimum_fee=minimum_fee,
            tier_threshold=tier_threshold,
            tier_lower_fee=tier_lower_fee,
            tier_upper_fee=tier_upper_fee,
            effective_from=rule_start,
            effective_to=effective_to,
        )
        self.session.add(rule)
        self.session.flush()
        self.audit.log(
            actor_id=actor_id,
            action="fees.rule.create",
            entity="fee_rule",
            entity_id=str(rule.fee_rule_id),
            reason=reason,
            metadata={"service_id": str(service_id), "calculation_type": rule_type},
            commit=False,
        )
        self.session.commit()
        self.session.refresh(rule)
        return rule

    def update_fee_rule(
        self,
        fee_rule_id: uuid.UUID,
        *,
        calculation_type: str,
        actor_id: str,
        reason: str,
        effective_from: datetime,
        effective_to: datetime | None,
        fixed_amount: Decimal | None,
        percentage: Decimal | None,
        minimum_fee: Decimal | None,
        tier_threshold: Decimal | None,
        tier_lower_fee: Decimal | None,
        tier_upper_fee: Decimal | None,
    ) -> FeeRule:
        rule = self.session.get(FeeRule, fee_rule_id)
        if rule is None:
            raise ConfigurationNotFoundError(f"Fee rule not found: {fee_rule_id}")
        rule_type = calculation_type.strip().upper()
        if effective_to is not None and effective_to <= effective_from:
            raise ValueError("effective_to must be later than effective_from")
        self._validate_rule(
            rule_type,
            fixed_amount,
            percentage,
            minimum_fee,
            tier_threshold,
            tier_lower_fee,
            tier_upper_fee,
        )
        rule.calculation_type = rule_type
        rule.effective_from = effective_from
        rule.effective_to = effective_to
        rule.fixed_amount = fixed_amount
        rule.percentage = percentage
        rule.minimum_fee = minimum_fee
        rule.tier_threshold = tier_threshold
        rule.tier_lower_fee = tier_lower_fee
        rule.tier_upper_fee = tier_upper_fee
        self.audit.log(
            actor_id=actor_id,
            action="fees.rule.update",
            entity="fee_rule",
            entity_id=str(rule.fee_rule_id),
            reason=reason,
            metadata={"service_id": str(rule.service_id), "calculation_type": rule_type},
            commit=False,
        )
        self.session.commit()
        self.session.refresh(rule)
        return rule

    @staticmethod
    def _validate_rule(
        calculation_type: str,
        fixed_amount: Decimal | None,
        percentage: Decimal | None,
        minimum_fee: Decimal | None,
        tier_threshold: Decimal | None,
        tier_lower_fee: Decimal | None,
        tier_upper_fee: Decimal | None,
    ) -> None:
        if calculation_type not in {FIXED, PERCENTAGE, TIERED}:
            raise ValueError("calculation_type must be FIXED, PERCENTAGE or TIERED")
        if calculation_type == FIXED:
            if fixed_amount is None:
                raise ValueError("fixed_amount is required for FIXED rules")
            _money(fixed_amount, "fixed_amount")
        elif calculation_type == PERCENTAGE:
            if percentage is None or minimum_fee is None:
                raise ValueError("percentage and minimum_fee are required for PERCENTAGE rules")
            if (
                not isinstance(percentage, Decimal)
                or not percentage.is_finite()
                or not ZERO <= percentage <= Decimal("1")
            ):
                raise ValueError("percentage must be a Decimal between 0 and 1")
            _money(minimum_fee, "minimum_fee")
        else:
            if any(value is None for value in (tier_threshold, tier_lower_fee, tier_upper_fee)):
                raise ValueError(
                    "tier_threshold, tier_lower_fee and tier_upper_fee "
                    "are required for TIERED rules"
                )
            _money(tier_threshold, "tier_threshold", allow_zero=False)
            _money(tier_lower_fee, "tier_lower_fee")
            _money(tier_upper_fee, "tier_upper_fee")

    def create_promotion(
        self,
        *,
        biller_id: uuid.UUID,
        start_date: date,
        end_date: date,
        actor_id: str,
        reason: str,
    ) -> Promotion:
        if self.session.get(Biller, biller_id) is None:
            raise ConfigurationNotFoundError(f"Biller not found: {biller_id}")
        if end_date < start_date:
            raise ValueError("end_date must be on or after start_date")
        promotion = Promotion(
            biller_id=biller_id,
            start_date=start_date,
            end_date=end_date,
            status=PROMOTION_ACTIVE,
        )
        self.session.add(promotion)
        self.session.flush()
        self.audit.log(
            actor_id=actor_id,
            action="fees.promotion.create",
            entity="promotion",
            entity_id=str(promotion.promotion_id),
            reason=reason,
            metadata={
                "biller_id": str(biller_id),
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat(),
            },
            commit=False,
        )
        self.session.commit()
        self.session.refresh(promotion)
        return promotion

    def update_promotion(
        self,
        promotion_id: uuid.UUID,
        *,
        start_date: date,
        end_date: date,
        status: str,
        actor_id: str,
        reason: str,
    ) -> Promotion:
        promotion = self.session.get(Promotion, promotion_id)
        if promotion is None:
            raise ConfigurationNotFoundError(f"Promotion not found: {promotion_id}")
        normalized_status = status.strip().upper()
        if end_date < start_date:
            raise ValueError("end_date must be on or after start_date")
        if normalized_status not in {"ACTIVE", "INACTIVE"}:
            raise ValueError("status must be ACTIVE or INACTIVE")
        promotion.start_date = start_date
        promotion.end_date = end_date
        promotion.status = normalized_status
        self.audit.log(
            actor_id=actor_id,
            action="fees.promotion.update",
            entity="promotion",
            entity_id=str(promotion.promotion_id),
            reason=reason,
            metadata={
                "biller_id": str(promotion.biller_id),
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat(),
                "status": normalized_status,
            },
            commit=False,
        )
        self.session.commit()
        self.session.refresh(promotion)
        return promotion

    def create_limit_policy(
        self,
        *,
        min_payment: Decimal,
        max_payment: Decimal,
        basic_daily_limit: Decimal,
        verified_daily_limit: Decimal,
        actor_id: str,
        reason: str,
        effective_from: datetime | None = None,
        effective_to: datetime | None = None,
    ) -> PaymentLimitPolicy:
        policy_start = effective_from or datetime.now(timezone.utc)
        if effective_to is not None and effective_to <= policy_start:
            raise ValueError("effective_to must be later than effective_from")
        values = {
            "min_payment": _money(min_payment, "min_payment", allow_zero=False),
            "max_payment": _money(max_payment, "max_payment", allow_zero=False),
            "basic_daily_limit": _money(basic_daily_limit, "basic_daily_limit", allow_zero=False),
            "verified_daily_limit": _money(
                verified_daily_limit, "verified_daily_limit", allow_zero=False
            ),
        }
        if values["max_payment"] < values["min_payment"]:
            raise ValueError("max_payment must be greater than or equal to min_payment")
        if values["verified_daily_limit"] < values["basic_daily_limit"]:
            raise ValueError("verified_daily_limit must be at least basic_daily_limit")
        policy = PaymentLimitPolicy(
            **values,
            effective_from=policy_start,
            effective_to=effective_to,
        )
        self.session.add(policy)
        self.session.flush()
        self.audit.log(
            actor_id=actor_id,
            action="limits.policy.create",
            entity="payment_limit_policy",
            entity_id=str(policy.policy_id),
            reason=reason,
            metadata={key: str(value) for key, value in values.items()},
            commit=False,
        )
        self.session.commit()
        self.session.refresh(policy)
        return policy

    def update_limit_policy(
        self,
        policy_id: uuid.UUID,
        *,
        min_payment: Decimal,
        max_payment: Decimal,
        basic_daily_limit: Decimal,
        verified_daily_limit: Decimal,
        actor_id: str,
        reason: str,
        effective_from: datetime,
        effective_to: datetime | None,
    ) -> PaymentLimitPolicy:
        old_policy = self.session.get(PaymentLimitPolicy, policy_id)
        if old_policy is None:
            raise ConfigurationNotFoundError(f"Payment limit policy not found: {policy_id}")
        new_effective_from = effective_from
        if new_effective_from.tzinfo is None:
            new_effective_from = new_effective_from.replace(tzinfo=timezone.utc)
        old_effective_from = old_policy.effective_from
        if old_effective_from.tzinfo is None:  # SQLite returns naive datetimes
            old_effective_from = old_effective_from.replace(tzinfo=timezone.utc)
        if new_effective_from <= old_effective_from:
            raise ValueError("effective_from must be later than the policy being replaced")
        if effective_to is not None and effective_to <= new_effective_from:
            raise ValueError("effective_to must be later than effective_from")
        old_effective_to = old_policy.effective_to
        if old_effective_to is not None:
            if old_effective_to.tzinfo is None:
                old_effective_to = old_effective_to.replace(tzinfo=timezone.utc)
            if new_effective_from >= old_effective_to:
                raise ValueError("the policy being replaced is not active at effective_from")

        values = {
            "min_payment": _money(min_payment, "min_payment", allow_zero=False),
            "max_payment": _money(max_payment, "max_payment", allow_zero=False),
            "basic_daily_limit": _money(basic_daily_limit, "basic_daily_limit", allow_zero=False),
            "verified_daily_limit": _money(
                verified_daily_limit, "verified_daily_limit", allow_zero=False
            ),
        }
        if values["max_payment"] < values["min_payment"]:
            raise ValueError("max_payment must be greater than or equal to min_payment")
        if values["verified_daily_limit"] < values["basic_daily_limit"]:
            raise ValueError("verified_daily_limit must be at least basic_daily_limit")

        # Keep the old settings for historical payments and create a new active version.
        old_policy.effective_to = new_effective_from
        new_policy = PaymentLimitPolicy(
            **values,
            effective_from=new_effective_from,
            effective_to=effective_to,
        )
        self.session.add(new_policy)
        self.session.flush()
        self.session.execute(
            update(Account)
            .where(Account.policy_id == old_policy.policy_id)
            .values(policy_id=new_policy.policy_id)
        )
        self.audit.log(
            actor_id=actor_id,
            action="limits.policy.update",
            entity="payment_limit_policy",
            entity_id=str(new_policy.policy_id),
            reason=reason,
            metadata={
                "replaces_policy_id": str(old_policy.policy_id),
                **{key: str(value) for key, value in values.items()},
            },
            commit=False,
        )
        self.session.commit()
        self.session.refresh(new_policy)
        return new_policy



class DatabaseFeeCalculator:
    """Calculate a fee using the currently effective database rule on every call."""

    def __init__(self, session: Session):
        self.session = session

    def calculate(
        self,
        service_id: uuid.UUID,
        amount: Decimal,
        *,
        biller_id: uuid.UUID | None = None,
        on_date: date | None = None,
    ) -> Decimal:
        if not isinstance(amount, Decimal):
            raise TypeError("amount must be a Decimal; do not use float for money")
        if not amount.is_finite() or amount <= ZERO:
            raise ValueError("amount must be finite and greater than zero")
        today = on_date or date.today()
        service = self.session.get(BillerService, service_id)
        if service is None:
            raise ConfigurationNotFoundError(f"Biller service not found: {service_id}")
        if biller_id is not None and biller_id != service.biller_id:
            raise ValueError("biller_id does not match the supplied service_id")
        promotion = self.session.scalar(
            select(Promotion).where(
                Promotion.biller_id == service.biller_id,
                Promotion.status == PROMOTION_ACTIVE,
                Promotion.start_date <= today,
                Promotion.end_date >= today,
            ).limit(1)
        )
        if promotion is not None:
            return ZERO

        # Effective timestamps use the real current time. `on_date` is only
        # an override for promotion dates, which are date-based in the contract.
        now = datetime.now(timezone.utc)
        rule = self.session.scalar(
            select(FeeRule)
            .where(
                FeeRule.service_id == service_id,
                FeeRule.effective_from <= now,
                or_(FeeRule.effective_to.is_(None), FeeRule.effective_to > now),
            )
            .order_by(FeeRule.effective_from.desc())
            .limit(1)
        )
        if rule is None:
            raise ConfigurationNotFoundError(f"No active fee rule for service: {service_id}")

        if rule.calculation_type == FIXED:
            fee = rule.fixed_amount
        elif rule.calculation_type == PERCENTAGE:
            percentage_fee = (amount * rule.percentage).quantize(
                CENT, rounding=ROUND_HALF_UP
            )
            fee = max(percentage_fee, rule.minimum_fee)
        elif rule.calculation_type == TIERED:
            fee = rule.tier_lower_fee if amount <= rule.tier_threshold else rule.tier_upper_fee
        else:
            raise FeeConfigurationError(
                f"Unsupported fee calculation type: {rule.calculation_type}"
            )
        return Decimal(fee).quantize(CENT, rounding=ROUND_HALF_UP)


class PaymentLimitPolicyService:
    """Resolve the limit policy assigned to an account or use the active default."""

    def __init__(self, session: Session):
        self.session = session

    def for_account(self, account: Account, *, now: datetime | None = None) -> PaymentLimitPolicy:
        current = now or datetime.now(timezone.utc)
        if current.tzinfo is None:
            current = current.replace(tzinfo=timezone.utc)

        if account.policy_id is not None:
            assigned = self.session.get(PaymentLimitPolicy, account.policy_id)
            if assigned is None:
                raise ConfigurationNotFoundError(f"Limit policy not found: {account.policy_id}")
            start = assigned.effective_from
            end = assigned.effective_to
            if start.tzinfo is None:  # SQLite returns naive datetimes
                start = start.replace(tzinfo=timezone.utc)
            if end is not None and end.tzinfo is None:
                end = end.replace(tzinfo=timezone.utc)
            if start <= current and (end is None or end > current):
                return assigned

        # An account can already point at a future-dated replacement policy.
        # Until it becomes effective, continue using the currently active policy.
        active = self.session.scalar(
            select(PaymentLimitPolicy)
            .where(
                PaymentLimitPolicy.effective_from <= current,
                or_(
                    PaymentLimitPolicy.effective_to.is_(None),
                    PaymentLimitPolicy.effective_to > current,
                ),
            )
            .order_by(PaymentLimitPolicy.effective_from.desc())
            .limit(1)
        )
        if active is None:
            raise ConfigurationNotFoundError("No active payment limit policy configured")
        return active


class CommissionService:
    """Prepare a commission record for a completed agent payment.

    The unique payment_id protects against creating two commission records for
    the same payment. Actual wallet credit is intentionally delegated to Ledger
    and must be called in the same transaction by Payment Processing.
    """

    def __init__(self, session: Session):
        self.session = session
        self.audit = AuditService(session)

    def prepare_commission(
        self,
        *,
        payment_id: uuid.UUID,
        agent_id: uuid.UUID,
        service_fee: Decimal,
    ) -> Commission:
        existing = self.session.scalar(
            select(Commission).where(Commission.payment_id == payment_id)
        )
        if existing is not None:
            if existing.agent_id != agent_id:
                raise ValueError("payment already has a commission for a different agent")
            return existing
        if self.session.get(Agent, agent_id) is None:
            raise ConfigurationNotFoundError(f"Agent not found: {agent_id}")
        amount = AgentCommissionCalculator().calculate(service_fee)
        commission = Commission(
            payment_id=payment_id,
            agent_id=agent_id,
            amount=amount,
            rate=DEFAULT_COMMISSION_RATE,
            status=COMMISSION_PENDING,
        )
        self.session.add(commission)
        self.session.flush()
        self.audit.log(
            actor_id="System",
            action="commission.prepare",
            entity="commission",
            entity_id=str(commission.commission_id),
            reason="Commission prepared for completed agent payment",
            metadata={
                "payment_id": str(payment_id),
                "amount": str(amount),
                "rate": str(DEFAULT_COMMISSION_RATE),
            },
            commit=False,
        )
        return commission

    def mark_credited(self, commission_id: uuid.UUID) -> Commission:
        """Mark a commission credited after Ledger posts its wallet entry.

        This method deliberately does not commit. Payment Processing should call
        it in the same transaction as the Ledger credit and payment completion.
        """
        commission = self.session.get(Commission, commission_id)
        if commission is None:
            raise ConfigurationNotFoundError(f"Commission not found: {commission_id}")
        if commission.status != "CREDITED":
            commission.status = "CREDITED"
            self.session.flush()
        return commission
