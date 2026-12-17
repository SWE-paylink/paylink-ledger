"""Persist biller customer inputs for retries and reconciliation."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d5e6f7a8b9c0"
down_revision: Union[str, Sequence[str], None] = "c4d5e6f7a8b9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "payments",
        sa.Column("customer_inputs", sa.JSON(), nullable=False, server_default="{}"),
    )
    op.alter_column("payments", "customer_inputs", server_default=None)


def downgrade() -> None:
    op.drop_column("payments", "customer_inputs")
