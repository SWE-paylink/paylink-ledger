"""Add retry tracking for Unknown payments."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c4d5e6f7a8b9"
down_revision: Union[str, Sequence[str], None] = "b2c3d4e5f6a7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "payments", sa.Column("retry_count", sa.Integer(), nullable=False, server_default="0")
    )
    op.add_column("payments", sa.Column("next_retry_at", sa.DateTime(timezone=True)))
    op.alter_column("payments", "retry_count", server_default=None)


def downgrade() -> None:
    op.drop_column("payments", "next_retry_at")
    op.drop_column("payments", "retry_count")
