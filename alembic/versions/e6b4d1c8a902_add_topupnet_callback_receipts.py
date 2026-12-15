"""Add durable idempotency receipts for TopUpNet callbacks.

Revision ID: e6b4d1c8a902
Revises: d31f6a9b2c40
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "e6b4d1c8a902"
down_revision: Union[str, Sequence[str], None] = "d31f6a9b2c40"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "topupnet_callback_receipts",
        sa.Column("receipt_id", sa.Uuid(), nullable=False),
        sa.Column("paylink_reference", sa.String(length=100), nullable=False),
        sa.Column("biller_transaction_id", sa.String(length=100), nullable=True),
        sa.Column("callback_status", sa.String(length=20), nullable=False),
        sa.Column("payload_hash", sa.String(length=64), nullable=False),
        sa.Column("duplicate_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column(
            "conflicting_duplicate_count",
            sa.Integer(),
            nullable=False,
            server_default="0",
        ),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_duplicate_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "callback_status IN ('SUCCESS', 'FAILURE')",
            name="ck_topupnet_callback_receipt_status",
        ),
        sa.CheckConstraint(
            "duplicate_count >= 0 AND conflicting_duplicate_count >= 0",
            name="ck_topupnet_callback_duplicate_counts_nonnegative",
        ),
        sa.PrimaryKeyConstraint("receipt_id"),
        sa.UniqueConstraint(
            "paylink_reference",
            name="uq_topupnet_callback_receipts_paylink_reference",
        ),
    )
    op.create_index(
        "ix_topupnet_callback_receipts_received_at",
        "topupnet_callback_receipts",
        ["received_at"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_topupnet_callback_receipts_received_at",
        table_name="topupnet_callback_receipts",
    )
    op.drop_table("topupnet_callback_receipts")
