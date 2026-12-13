"""seed the three mock billers (ElectroCo, AquaCo, TopUpNet)

Revision ID: f1a6d4c7b3e8
Revises: e5b8c3a1d9f2
Create Date: 2026-12-12 12:05:00.000000

Data only. An admin can edit or disable these through /api/admin/*.
Assumption: limits are 5 - 10,000 EGP for electricity and water, 5 - 1,000 EGP for top-up.
"""
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f1a6d4c7b3e8'
down_revision: Union[str, Sequence[str], None] = 'e5b8c3a1d9f2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# (biller, service, min, max, input field name, field type)
SEED = [
    ("ElectroCo", "Electricity Bill", "5.00", "10000.00", "meter_number", "NUMBER"),
    ("AquaCo", "Water Bill", "5.00", "10000.00", "account_number", "NUMBER"),
    ("TopUpNet", "Mobile Top-up", "5.00", "1000.00", "phone_number", "PHONE"),
]

billers = sa.table(
    "billers",
    sa.column("biller_id", sa.Uuid()), sa.column("name", sa.String()),
    sa.column("status", sa.String()), sa.column("created_at", sa.DateTime(timezone=True)),
)
services = sa.table(
    "biller_services",
    sa.column("service_id", sa.Uuid()), sa.column("biller_id", sa.Uuid()),
    sa.column("name", sa.String()), sa.column("min_amount", sa.Numeric(18, 2)),
    sa.column("max_amount", sa.Numeric(18, 2)), sa.column("status", sa.String()),
)
fields = sa.table(
    "service_input_fields",
    sa.column("field_id", sa.Uuid()), sa.column("service_id", sa.Uuid()),
    sa.column("field_name", sa.String()), sa.column("field_type", sa.String()),
    sa.column("is_required", sa.Boolean()),
)


def upgrade() -> None:
    """Upgrade data."""
    now = datetime.now(timezone.utc)
    for biller, service, low, high, field_name, field_type in SEED:
        biller_id, service_id = uuid.uuid4(), uuid.uuid4()
        op.bulk_insert(billers, [
            {"biller_id": biller_id, "name": biller, "status": "ACTIVE", "created_at": now}
        ])
        op.bulk_insert(services, [
            {"service_id": service_id, "biller_id": biller_id, "name": service,
             "min_amount": Decimal(low), "max_amount": Decimal(high), "status": "ACTIVE"}
        ])
        op.bulk_insert(fields, [
            {"field_id": uuid.uuid4(), "service_id": service_id, "field_name": field_name,
             "field_type": field_type, "is_required": True}
        ])


def downgrade() -> None:
    """Remove only the seeded billers (tables are dropped by the previous migration)."""
    names = [row[0] for row in SEED]
    bind = op.get_bind()
    for name in names:
        bind.execute(sa.text(
            "DELETE FROM service_input_fields WHERE service_id IN (SELECT service_id FROM "
            "biller_services WHERE biller_id IN (SELECT biller_id FROM billers WHERE name = :n))"
        ), {"n": name})
        bind.execute(sa.text(
            "DELETE FROM biller_services WHERE biller_id IN "
            "(SELECT biller_id FROM billers WHERE name = :n)"
        ), {"n": name})
        bind.execute(sa.text("DELETE FROM billers WHERE name = :n"), {"n": name})
