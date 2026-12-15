"""Create runtime fee, promotion, commission and payment-limit tables.

Revision ID: d31f6a9b2c40
Revises: a3c9e7f2b5d1

This revision is based on the current main branch after the Biller Catalog merge.
It adds real foreign keys to billers, biller_services and agents. The payments
module is not in main yet, so commissions.payment_id remains a unique UUID
column until Person 2 supplies the payments table.
"""
from datetime import datetime, timezone
from decimal import Decimal
import uuid
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d31f6a9b2c40"
down_revision: Union[str, Sequence[str], None] = "a3c9e7f2b5d1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

DEFAULT_POLICY_ID = uuid.UUID("00000000-0000-0000-0000-000000000001")


def upgrade() -> None:
    bind = op.get_bind()
    now = datetime.now(timezone.utc)

    # A single active policy contains the project-wide single-payment and daily limits.
    op.create_table(
        "payment_limit_policies",
        sa.Column("policy_id", sa.Uuid(), nullable=False),
        sa.Column("min_payment", sa.Numeric(18, 2), nullable=False),
        sa.Column("max_payment", sa.Numeric(18, 2), nullable=False),
        sa.Column("basic_daily_limit", sa.Numeric(18, 2), nullable=False),
        sa.Column("verified_daily_limit", sa.Numeric(18, 2), nullable=False),
        sa.Column("effective_from", sa.DateTime(timezone=True), nullable=False),
        sa.Column("effective_to", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("min_payment > 0", name="ck_limit_policy_min_positive"),
        sa.CheckConstraint("max_payment >= min_payment", name="ck_limit_policy_max_gte_min"),
        sa.CheckConstraint(
            "verified_daily_limit >= basic_daily_limit",
            name="ck_limit_policy_verified_gte_basic",
        ),
        sa.CheckConstraint(
            "effective_to IS NULL OR effective_to > effective_from",
            name="ck_limit_policy_effective_range",
        ),
        sa.PrimaryKeyConstraint("policy_id"),
    )
    op.create_index(
        "ix_limit_policy_effective",
        "payment_limit_policies",
        ["effective_from", "effective_to"],
    )
    limit_table = sa.table(
        "payment_limit_policies",
        sa.column("policy_id", sa.Uuid()),
        sa.column("min_payment", sa.Numeric(18, 2)),
        sa.column("max_payment", sa.Numeric(18, 2)),
        sa.column("basic_daily_limit", sa.Numeric(18, 2)),
        sa.column("verified_daily_limit", sa.Numeric(18, 2)),
        sa.column("effective_from", sa.DateTime(timezone=True)),
        sa.column("effective_to", sa.DateTime(timezone=True)),
    )
    op.bulk_insert(
        limit_table,
        [{
            "policy_id": DEFAULT_POLICY_ID,
            "min_payment": Decimal("5.00"),
            "max_payment": Decimal("10000.00"),
            "basic_daily_limit": Decimal("5000.00"),
            "verified_daily_limit": Decimal("30000.00"),
            "effective_from": now,
            "effective_to": None,
        }],
    )
    op.create_foreign_key(
        "fk_accounts_policy_id_payment_limit_policies",
        "accounts",
        "payment_limit_policies",
        ["policy_id"],
        ["policy_id"],
    )

    # Fee rules now reference the real Biller Catalog services merged in PR #24.
    op.create_table(
        "fee_rules",
        sa.Column("fee_rule_id", sa.Uuid(), nullable=False),
        sa.Column("service_id", sa.Uuid(), nullable=False),
        sa.Column("calculation_type", sa.String(20), nullable=False),
        sa.Column("fixed_amount", sa.Numeric(18, 2), nullable=True),
        sa.Column("percentage", sa.Numeric(9, 6), nullable=True),
        sa.Column("minimum_fee", sa.Numeric(18, 2), nullable=True),
        sa.Column("tier_threshold", sa.Numeric(18, 2), nullable=True),
        sa.Column("tier_lower_fee", sa.Numeric(18, 2), nullable=True),
        sa.Column("tier_upper_fee", sa.Numeric(18, 2), nullable=True),
        sa.Column("effective_from", sa.DateTime(timezone=True), nullable=False),
        sa.Column("effective_to", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "calculation_type IN ('FIXED', 'PERCENTAGE', 'TIERED')",
            name="ck_fee_rules_calculation_type",
        ),
        sa.CheckConstraint(
            "fixed_amount IS NULL OR fixed_amount >= 0",
            name="ck_fee_rules_fixed_nonnegative",
        ),
        sa.CheckConstraint(
            "percentage IS NULL OR (percentage >= 0 AND percentage <= 1)",
            name="ck_fee_rules_rate_range",
        ),
        sa.CheckConstraint(
            "minimum_fee IS NULL OR minimum_fee >= 0",
            name="ck_fee_rules_minimum_nonnegative",
        ),
        sa.CheckConstraint(
            "tier_threshold IS NULL OR tier_threshold > 0",
            name="ck_fee_rules_threshold_positive",
        ),
        sa.CheckConstraint(
            "tier_lower_fee IS NULL OR tier_lower_fee >= 0",
            name="ck_fee_rules_lower_nonnegative",
        ),
        sa.CheckConstraint(
            "tier_upper_fee IS NULL OR tier_upper_fee >= 0",
            name="ck_fee_rules_upper_nonnegative",
        ),
        sa.CheckConstraint(
            "effective_to IS NULL OR effective_to > effective_from",
            name="ck_fee_rules_effective_range",
        ),
        sa.ForeignKeyConstraint(["service_id"], ["biller_services.service_id"]),
        sa.PrimaryKeyConstraint("fee_rule_id"),
    )
    op.create_index(
        "ix_fee_rules_service_effective",
        "fee_rules",
        ["service_id", "effective_from"],
    )

    op.create_table(
        "promotions",
        sa.Column("promotion_id", sa.Uuid(), nullable=False),
        sa.Column("biller_id", sa.Uuid(), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.CheckConstraint("end_date >= start_date", name="ck_promotions_date_range"),
        sa.CheckConstraint("status IN ('ACTIVE', 'INACTIVE')", name="ck_promotions_status"),
        sa.ForeignKeyConstraint(["biller_id"], ["billers.biller_id"]),
        sa.PrimaryKeyConstraint("promotion_id"),
    )
    op.create_index(
        "ix_promotions_biller_dates",
        "promotions",
        ["biller_id", "start_date", "end_date"],
    )

    # Payment Processing has not yet added its payments table; payment_id is
    # kept unique so a payment can never create two commission records.
    op.create_table(
        "commissions",
        sa.Column("commission_id", sa.Uuid(), nullable=False),
        sa.Column("payment_id", sa.Uuid(), nullable=False),
        sa.Column("agent_id", sa.Uuid(), nullable=False),
        sa.Column("amount", sa.Numeric(18, 2), nullable=False),
        sa.Column("rate", sa.Numeric(9, 6), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("amount >= 0", name="ck_commissions_amount_nonnegative"),
        sa.CheckConstraint("rate >= 0 AND rate <= 1", name="ck_commissions_rate_range"),
        sa.CheckConstraint("status IN ('PENDING', 'CREDITED')", name="ck_commissions_status"),
        sa.ForeignKeyConstraint(["agent_id"], ["agents.agent_id"]),
        sa.PrimaryKeyConstraint("commission_id"),
        sa.UniqueConstraint("payment_id", name="uq_commissions_payment_id"),
    )
    op.create_foreign_key(
        "fk_ledger_entries_commission_id_commissions",
        "ledger_entries",
        "commissions",
        ["commission_id"],
        ["commission_id"],
    )

    # Seed fee values against the actual seeded biller/service records.
    # NetCo/Internet is optional in this phase and is not seeded in the catalog.
    fee_table = sa.table(
        "fee_rules",
        sa.column("fee_rule_id", sa.Uuid()),
        sa.column("service_id", sa.Uuid()),
        sa.column("calculation_type", sa.String(20)),
        sa.column("fixed_amount", sa.Numeric(18, 2)),
        sa.column("percentage", sa.Numeric(9, 6)),
        sa.column("minimum_fee", sa.Numeric(18, 2)),
        sa.column("tier_threshold", sa.Numeric(18, 2)),
        sa.column("tier_lower_fee", sa.Numeric(18, 2)),
        sa.column("tier_upper_fee", sa.Numeric(18, 2)),
        sa.column("effective_from", sa.DateTime(timezone=True)),
        sa.column("effective_to", sa.DateTime(timezone=True)),
    )
    default_fee_rules = [
        ("ElectroCo", "Electricity Bill", "FIXED", Decimal("2.50"), None, None, None, None, None),
        ("AquaCo", "Water Bill", "FIXED", Decimal("2.50"), None, None, None, None, None),
        ("TopUpNet", "Mobile Top-up", "PERCENTAGE", None, Decimal("0.015000"), Decimal("1.00"), None, None, None),
    ]
    for biller_name, service_name, kind, fixed, rate, minimum, threshold, lower, upper in default_fee_rules:
        service_id = bind.execute(
            sa.text(
                "SELECT s.service_id FROM biller_services AS s "
                "JOIN billers AS b ON b.biller_id = s.biller_id "
                "WHERE b.name = :biller AND s.name = :service"
            ),
            {"biller": biller_name, "service": service_name},
        ).scalar_one()
        op.bulk_insert(
            fee_table,
            [{
                "fee_rule_id": uuid.uuid4(),
                "service_id": service_id,
                "calculation_type": kind,
                "fixed_amount": fixed,
                "percentage": rate,
                "minimum_fee": minimum,
                "tier_threshold": threshold,
                "tier_lower_fee": lower,
                "tier_upper_fee": upper,
                "effective_from": now,
                "effective_to": None,
            }],
        )


def downgrade() -> None:
    op.drop_constraint(
        "fk_ledger_entries_commission_id_commissions",
        "ledger_entries",
        type_="foreignkey",
    )
    op.drop_table("commissions")
    op.drop_index("ix_promotions_biller_dates", table_name="promotions")
    op.drop_table("promotions")
    op.drop_index("ix_fee_rules_service_effective", table_name="fee_rules")
    op.drop_table("fee_rules")
    op.drop_constraint(
        "fk_accounts_policy_id_payment_limit_policies",
        "accounts",
        type_="foreignkey",
    )
    op.drop_index("ix_limit_policy_effective", table_name="payment_limit_policies")
    op.drop_table("payment_limit_policies")
