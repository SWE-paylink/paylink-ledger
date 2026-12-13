"""link audit logs to ledger entries and make them append-only

Revision ID: a3c9e7f2b5d1
Revises: f1a6d4c7b3e8
Create Date: 2026-12-12 18:00:00.000000

NFR-5 needs "every ledger entry has an audit record" to be checkable in the database,
so audit_logs gets a nullable, unique foreign key to ledger_entries (financial records
set it, admin records leave it NULL). Existing financial records are linked first, then
the table is made append-only with a trigger, like ledger_entries.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a3c9e7f2b5d1'
down_revision: Union[str, Sequence[str], None] = 'f1a6d4c7b3e8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('audit_logs', sa.Column('ledger_entry_id', sa.Uuid(), nullable=True))
    op.create_foreign_key(
        'fk_audit_logs_ledger_entry_id', 'audit_logs', 'ledger_entries',
        ['ledger_entry_id'], ['entry_id'],
    )
    op.create_unique_constraint('uq_audit_logs_ledger_entry_id', 'audit_logs', ['ledger_entry_id'])

    # Link the records written before this migration (they stored the entry id as text).
    op.execute(
        """
        UPDATE audit_logs AS a
        SET ledger_entry_id = l.entry_id
        FROM ledger_entries AS l
        WHERE a.entity = 'ledger_entry' AND a.entity_id = l.entry_id::text
        """
    )

    # The audit log is append-only: the database itself refuses UPDATE and DELETE.
    op.execute(
        """
        CREATE FUNCTION audit_logs_block_changes() RETURNS trigger AS $$
        BEGIN
            RAISE EXCEPTION 'audit_logs is append-only: % is not allowed', TG_OP;
        END;
        $$ LANGUAGE plpgsql;
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_audit_logs_immutable
        BEFORE UPDATE OR DELETE ON audit_logs
        FOR EACH ROW EXECUTE FUNCTION audit_logs_block_changes();
        """
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.execute("DROP TRIGGER IF EXISTS trg_audit_logs_immutable ON audit_logs")
    op.execute("DROP FUNCTION IF EXISTS audit_logs_block_changes()")
    op.drop_constraint('uq_audit_logs_ledger_entry_id', 'audit_logs', type_='unique')
    op.drop_constraint('fk_audit_logs_ledger_entry_id', 'audit_logs', type_='foreignkey')
    op.drop_column('audit_logs', 'ledger_entry_id')
