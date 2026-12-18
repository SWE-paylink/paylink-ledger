"""Prevent duplicate notification rows for one payment event and channel."""

from typing import Sequence, Union

from alembic import op


revision: str = "d6e7f8a9b0c1"
down_revision: Union[str, Sequence[str], None] = "c5d6e7f8a9b0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_unique_constraint(
        "uq_notifications_event_channel",
        "notifications",
        ["payment_id", "channel", "message"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_notifications_event_channel", "notifications", type_="unique"
    )
