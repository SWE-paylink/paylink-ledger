import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    event,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.ledger import models as _ledger_models  # noqa: F401  (registers ledger_entries for the FK)


class AuditLog(Base):
    """Who did what, when and why. Append-only, like the ledger.

    Financial record: ledger_entry_id is set (one audit record per ledger entry).
    Admin / system record: ledger_entry_id is NULL.
    """

    __tablename__ = "audit_logs"
    __table_args__ = (
        UniqueConstraint("ledger_entry_id", name="uq_audit_logs_ledger_entry_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ledger_entry_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("ledger_entries.entry_id", name="fk_audit_logs_ledger_entry_id"),
        nullable=True,
    )
    actor_id: Mapped[str] = mapped_column(String(100), nullable=False)
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    entity: Mapped[str] = mapped_column(String(100), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(100), nullable=False)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    extra_data: Mapped[dict | None] = mapped_column("metadata", JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )


class ImmutableAuditError(Exception):
    """Audit records can only be inserted, never changed or deleted."""


@event.listens_for(AuditLog, "before_update")
def _block_update(mapper, connection, target):
    raise ImmutableAuditError("audit records are immutable")


@event.listens_for(AuditLog, "before_delete")
def _block_delete(mapper, connection, target):
    raise ImmutableAuditError("audit records are immutable")
