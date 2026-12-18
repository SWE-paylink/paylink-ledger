"""Create persisted reconciliation reports and items."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c5d6e7f8a9b0"
down_revision: Union[str, Sequence[str], None] = (
    "f7c9a2d1e5b8",
    "d5e6f7a8b9c0",
)
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "reconciliation_reports",
        sa.Column("report_id", sa.Uuid(), nullable=False),
        sa.Column("biller_name", sa.String(length=150), nullable=False),
        sa.Column("file_day", sa.Date(), nullable=False),
        sa.Column("matched_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("discrepancy_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("applied_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("report_id"),
    )
    op.create_table(
        "reconciliation_items",
        sa.Column("item_id", sa.Uuid(), nullable=False),
        sa.Column("report_id", sa.Uuid(), nullable=False),
        sa.Column("reference", sa.String(length=100), nullable=False),
        sa.Column("kind", sa.String(length=50), nullable=False),
        sa.Column("payment_status", sa.String(length=30), nullable=True),
        sa.Column("record_status", sa.String(length=30), nullable=True),
        sa.Column("proposed_status", sa.String(length=30), nullable=True),
        sa.Column("applied", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("note", sa.Text(), nullable=False, server_default=""),
        sa.ForeignKeyConstraint(["report_id"], ["reconciliation_reports.report_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("item_id"),
    )
    op.create_index("ix_reconciliation_items_report_id", "reconciliation_items", ["report_id"])
    op.create_index("ix_reconciliation_items_reference", "reconciliation_items", ["reference"])


def downgrade() -> None:
    op.drop_index("ix_reconciliation_items_reference", table_name="reconciliation_items")
    op.drop_index("ix_reconciliation_items_report_id", table_name="reconciliation_items")
    op.drop_table("reconciliation_items")
    op.drop_table("reconciliation_reports")
