"""Merge the notification and Member 3 migration branches.

Revision ID: f7c9a2d1e5b8
Revises: b4d7a1c9e3f6, e6b4d1c8a902
"""

from typing import Sequence, Union

revision: str = "f7c9a2d1e5b8"
down_revision: Union[str, Sequence[str], None] = (
    "b4d7a1c9e3f6",
    "e6b4d1c8a902",
)
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
