"""Tests for runtime-editable fees, promotions and payment limit policies."""

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

from app.accounts.models import Account, Agent, Customer
from app.catalog.models import Biller, BillerService
from app.fees.models import Commission, PaymentLimitPolicy
from app.fees.service import (
    CommissionService,
    DatabaseFeeCalculator,
    FeeConfigurationService,
    PaymentLimitPolicyService,
)


def add_service(session, biller_name: str = "Test Biller", service_name: str = "Test Service"):
    biller = Biller(name=biller_name)
    service = BillerService(
        biller=biller,
        name=service_name,
        min_amount=Decimal("5.00"),
        max_amount=Decimal("10000.00"),
    )
    session.add(biller)
    session.flush()
    return biller, service


def test_database_fee_rule_change_is_seen_without_recreating_calculator(session) -> None:
    _, service = add_service(session)
    session.flush()
    admin = FeeConfigurationService(session)
    rule = admin.create_fee_rule(
        service_id=service.service_id,
        calculation_type="FIXED",
        fixed_amount=Decimal("2.50"),
        actor_id="admin-1",
        reason="Initial electricity fee",
    )
    calculator = DatabaseFeeCalculator(session)

    assert calculator.calculate(service.service_id, Decimal("100.00")) == Decimal("2.50")

    # Close the existing configuration, then create a new effective value.
    now = datetime.now(timezone.utc)
    admin.update_fee_rule(
        rule.fee_rule_id,
        calculation_type="FIXED",
        effective_from=now,
        effective_to=None,
        fixed_amount=Decimal("3.00"),
        percentage=None,
        minimum_fee=None,
        tier_threshold=None,
        tier_lower_fee=None,
        tier_upper_fee=None,
        actor_id="admin-1",
        reason="Update electricity fee",
    )

    assert calculator.calculate(service.service_id, Decimal("100.00")) == Decimal("3.00")


def test_database_fee_rule_supports_percentage_and_minimum(session) -> None:
    _, service = add_service(session, "Mobile Test Biller", "Mobile Top-up")
    session.flush()
    FeeConfigurationService(session).create_fee_rule(
        service_id=service.service_id,
        calculation_type="PERCENTAGE",
        percentage=Decimal("0.015000"),
        minimum_fee=Decimal("1.00"),
        actor_id="admin-1",
        reason="Configure mobile fee",
    )
    calculator = DatabaseFeeCalculator(session)

    assert calculator.calculate(service.service_id, Decimal("50.00")) == Decimal("1.00")
    assert calculator.calculate(service.service_id, Decimal("100.00")) == Decimal("1.50")


def test_database_fee_rule_supports_internet_boundary(session) -> None:
    _, service = add_service(session, "NetCo", "Internet Bill")
    session.flush()
    FeeConfigurationService(session).create_fee_rule(
        service_id=service.service_id,
        calculation_type="TIERED",
        tier_threshold=Decimal("200.00"),
        tier_lower_fee=Decimal("2.00"),
        tier_upper_fee=Decimal("4.00"),
        actor_id="admin-1",
        reason="Configure internet tiers",
    )
    calculator = DatabaseFeeCalculator(session)

    assert calculator.calculate(service.service_id, Decimal("199.99")) == Decimal("2.00")
    assert calculator.calculate(service.service_id, Decimal("200.00")) == Decimal("2.00")
    assert calculator.calculate(service.service_id, Decimal("200.01")) == Decimal("4.00")


def test_active_promotion_waives_fee_using_service_biller(session) -> None:
    biller, service = add_service(session, "Promotion Biller", "Electricity")
    session.flush()
    admin = FeeConfigurationService(session)
    admin.create_fee_rule(
        service_id=service.service_id,
        calculation_type="FIXED",
        fixed_amount=Decimal("2.50"),
        actor_id="admin-1",
        reason="Configure electricity fee",
    )
    admin.create_promotion(
        biller_id=biller.biller_id,
        start_date=date(2026, 1, 1),
        end_date=date(2027, 1, 1),
        actor_id="admin-1",
        reason="Promotion period",
    )

    assert DatabaseFeeCalculator(session).calculate(
        service.service_id,
        Decimal("100.00"),
        on_date=date(2026, 12, 13),
    ) == Decimal("0.00")


def test_limit_policy_update_creates_new_effective_version(session) -> None:
    admin = FeeConfigurationService(session)
    old_policy = admin.create_limit_policy(
        min_payment=Decimal("5.00"),
        max_payment=Decimal("10000.00"),
        basic_daily_limit=Decimal("5000.00"),
        verified_daily_limit=Decimal("30000.00"),
        actor_id="admin-1",
        reason="Initial limit values",
    )
    effective_from = datetime.now(timezone.utc) + timedelta(days=1)

    new_policy = admin.update_limit_policy(
        old_policy.policy_id,
        min_payment=Decimal("10.00"),
        max_payment=Decimal("8000.00"),
        basic_daily_limit=Decimal("6000.00"),
        verified_daily_limit=Decimal("25000.00"),
        actor_id="admin-1",
        reason="Update limit values",
        effective_from=effective_from,
        effective_to=None,
    )

    assert new_policy.policy_id != old_policy.policy_id
    retired_at = session.get(PaymentLimitPolicy, old_policy.policy_id).effective_to
    assert retired_at.replace(tzinfo=timezone.utc) == effective_from
    assert new_policy.min_payment == Decimal("10.00")


def test_policy_resolves_basic_and_verified_daily_limits(session) -> None:
    policy = PaymentLimitPolicy(
        min_payment=Decimal("5.00"),
        max_payment=Decimal("10000.00"),
        basic_daily_limit=Decimal("5000.00"),
        verified_daily_limit=Decimal("30000.00"),
        effective_from=datetime(2026, 1, 1, tzinfo=timezone.utc),
    )
    session.add(policy)
    session.flush()

    assert policy.daily_limit_for("BASIC") == Decimal("5000.00")
    assert policy.daily_limit_for("VERIFIED") == Decimal("30000.00")


def test_commission_record_is_unique_for_a_payment(session) -> None:
    agent = Agent(name="Test Agent", contact_number="01000000000")
    session.add(agent)
    session.flush()
    payment_id = uuid4()
    service = CommissionService(session)

    first = service.prepare_commission(
        payment_id=payment_id,
        agent_id=agent.agent_id,
        service_fee=Decimal("2.50"),
    )
    second = service.prepare_commission(
        payment_id=payment_id,
        agent_id=agent.agent_id,
        service_fee=Decimal("9.00"),
    )

    assert first.commission_id == second.commission_id
    assert first.amount == Decimal("1.00")
    assert first.rate == Decimal("0.400000")
    assert session.query(Commission).count() == 1

    assert service.mark_credited(first.commission_id).status == "CREDITED"
    assert service.mark_credited(first.commission_id).status == "CREDITED"


def test_account_with_future_policy_keeps_current_policy_until_effective_date(session) -> None:
    admin = FeeConfigurationService(session)
    old_policy = admin.create_limit_policy(
        min_payment=Decimal("5.00"),
        max_payment=Decimal("10000.00"),
        basic_daily_limit=Decimal("5000.00"),
        verified_daily_limit=Decimal("30000.00"),
        actor_id="admin-1",
        reason="Current limits",
    )
    customer = Customer(name="Policy Test", phone_number="01099990000")
    account = Account(customer=customer, policy_id=old_policy.policy_id)
    session.add(account)
    session.flush()

    before_start_time = datetime.now(timezone.utc)
    future_start = before_start_time + timedelta(days=1)
    new_policy = admin.update_limit_policy(
        old_policy.policy_id,
        min_payment=Decimal("10.00"),
        max_payment=Decimal("8000.00"),
        basic_daily_limit=Decimal("6000.00"),
        verified_daily_limit=Decimal("25000.00"),
        actor_id="admin-1",
        reason="Schedule new limits",
        effective_from=future_start,
        effective_to=None,
    )
    service = PaymentLimitPolicyService(session)

    before_start = service.for_account(account, now=before_start_time)
    on_start = service.for_account(account, now=future_start)

    assert before_start.policy_id == old_policy.policy_id
    assert on_start.policy_id == new_policy.policy_id
