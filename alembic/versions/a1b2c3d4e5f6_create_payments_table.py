"""Create the payments table."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a1b2c3d4e5f6"
down_revision: Union[str, Sequence[str], None] = "f7c9a2d1e5b8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "payments",
        sa.Column("payment_id", sa.Uuid(), nullable=False),
        sa.Column("reference", sa.String(length=100), nullable=False),
        sa.Column("idempotency_key", sa.String(length=150), nullable=False),
        sa.Column("wallet_id", sa.Uuid(), nullable=False),
        sa.Column("service_id", sa.Uuid(), nullable=False),
        sa.Column("bill_amount", sa.Numeric(18, 2), nullable=False),
        sa.Column("fee_amount", sa.Numeric(18, 2), nullable=False),
        sa.Column("total_amount", sa.Numeric(18, 2), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("failure_reason", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("bill_amount > 0", name="ck_payments_bill_amount_positive"),
        sa.CheckConstraint("fee_amount >= 0", name="ck_payments_fee_amount_nonnegative"),
        sa.CheckConstraint("total_amount > 0", name="ck_payments_total_amount_positive"),
        sa.CheckConstraint(
            "status IN ('Initiated', 'FundsHeld', 'SentToBiller', 'Completed', "
            "'Failed', 'Unknown', 'Rejected', 'Refunded')",
            name="ck_payments_status",
        ),
        sa.ForeignKeyConstraint(["wallet_id"], ["wallets.wallet_id"]),
        sa.ForeignKeyConstraint(["service_id"], ["biller_services.service_id"]),
        sa.PrimaryKeyConstraint("payment_id"),
        sa.UniqueConstraint("reference"),
        sa.UniqueConstraint("idempotency_key"),
    )
    op.create_index("ix_payments_wallet_id", "payments", ["wallet_id"])
    op.create_index("ix_payments_service_id", "payments", ["service_id"])


def downgrade() -> None:
    op.drop_index("ix_payments_service_id", table_name="payments")
    op.drop_index("ix_payments_wallet_id", table_name="payments")
    op.drop_table("payments")
