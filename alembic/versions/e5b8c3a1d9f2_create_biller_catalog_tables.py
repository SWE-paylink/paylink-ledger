"""create biller catalog tables

Revision ID: e5b8c3a1d9f2
Revises: a7d4e2b9c1f3
Create Date: 2026-12-12 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e5b8c3a1d9f2'
down_revision: Union[str, Sequence[str], None] = 'a7d4e2b9c1f3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('billers',
    sa.Column('biller_id', sa.Uuid(), nullable=False),
    sa.Column('name', sa.String(length=150), nullable=False),
    sa.Column('status', sa.String(length=20), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("status IN ('ACTIVE', 'DISABLED')", name='ck_billers_status'),
    sa.PrimaryKeyConstraint('biller_id'),
    sa.UniqueConstraint('name')
    )
    op.create_table('biller_services',
    sa.Column('service_id', sa.Uuid(), nullable=False),
    sa.Column('biller_id', sa.Uuid(), nullable=False),
    sa.Column('name', sa.String(length=150), nullable=False),
    sa.Column('min_amount', sa.Numeric(precision=18, scale=2), nullable=False),
    sa.Column('max_amount', sa.Numeric(precision=18, scale=2), nullable=False),
    sa.Column('status', sa.String(length=20), nullable=False),
    sa.CheckConstraint("status IN ('ACTIVE', 'DISABLED')", name='ck_biller_services_status'),
    sa.CheckConstraint('min_amount > 0', name='ck_biller_services_min_positive'),
    sa.CheckConstraint('max_amount >= min_amount', name='ck_biller_services_range'),
    sa.ForeignKeyConstraint(['biller_id'], ['billers.biller_id'], ),
    sa.PrimaryKeyConstraint('service_id'),
    sa.UniqueConstraint('biller_id', 'name', name='uq_biller_services_biller_name')
    )
    op.create_index(op.f('ix_biller_services_biller_id'), 'biller_services', ['biller_id'], unique=False)
    op.create_table('service_input_fields',
    sa.Column('field_id', sa.Uuid(), nullable=False),
    sa.Column('service_id', sa.Uuid(), nullable=False),
    sa.Column('field_name', sa.String(length=100), nullable=False),
    sa.Column('field_type', sa.String(length=30), nullable=False),
    sa.Column('is_required', sa.Boolean(), nullable=False),
    sa.CheckConstraint("field_type IN ('TEXT', 'NUMBER', 'PHONE')", name='ck_service_input_fields_type'),
    sa.ForeignKeyConstraint(['service_id'], ['biller_services.service_id'], ),
    sa.PrimaryKeyConstraint('field_id'),
    sa.UniqueConstraint('service_id', 'field_name', name='uq_service_input_fields_name')
    )
    op.create_index(op.f('ix_service_input_fields_service_id'), 'service_input_fields', ['service_id'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_service_input_fields_service_id'), table_name='service_input_fields')
    op.drop_table('service_input_fields')
    op.drop_index(op.f('ix_biller_services_biller_id'), table_name='biller_services')
    op.drop_table('biller_services')
    op.drop_table('billers')
