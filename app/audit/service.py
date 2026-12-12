import uuid
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.audit.models import AuditLog
from app.ledger.models import LedgerEntry

MAX_MISSING_IDS = 100  # the coverage report lists at most this many unaudited entries


@dataclass
class AuditPage:
    items: list[AuditLog]
    total: int


@dataclass
class LedgerCoverage:
    """NFR-5: share of ledger entries that have an audit record. Must be 100%."""

    total_entries: int
    audited_entries: int
    percentage: Decimal
    missing_entry_ids: list[uuid.UUID] = field(default_factory=list)


class AuditService:
    def __init__(self, session: Session):
        self.session = session

    def log(
        self,
        actor_id: str,
        action: str,
        entity: str,
        entity_id: str,
        reason: str | None = None,
        metadata: dict | None = None,
        commit: bool = True,
        ledger_entry_id: uuid.UUID | None = None,
    ) -> AuditLog:
        record = AuditLog(
            actor_id=actor_id,
            action=action,
            entity=entity,
            entity_id=entity_id,
            reason=reason,
            extra_data=metadata,
            ledger_entry_id=ledger_entry_id,
        )
        self.session.add(record)
        if commit:
            self.session.commit()
            self.session.refresh(record)
        else:
            # join the caller's transaction: audit and business change commit together
            self.session.flush()
        return record

    # ------------------------------------------------------------------ reading
    def search(
        self,
        entity: str | None = None,
        entity_id: str | None = None,
        actor_id: str | None = None,
        action: str | None = None,
        payment_id: uuid.UUID | None = None,
        ledger_entry_id: uuid.UUID | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> AuditPage:
        """Newest first. payment_id follows the ledger link, so one payment's whole
        money history (hold, charge, refund ...) comes back together."""
        conditions = []
        if entity:
            conditions.append(AuditLog.entity == entity)
        if entity_id:
            conditions.append(AuditLog.entity_id == entity_id)
        if actor_id:
            conditions.append(AuditLog.actor_id == actor_id)
        if action:
            conditions.append(AuditLog.action == action)
        if ledger_entry_id:
            conditions.append(AuditLog.ledger_entry_id == ledger_entry_id)
        if date_from:
            conditions.append(AuditLog.created_at >= date_from)
        if date_to:
            conditions.append(AuditLog.created_at <= date_to)

        base = select(AuditLog)
        count = select(func.count()).select_from(AuditLog)
        if payment_id:
            join_on = AuditLog.ledger_entry_id == LedgerEntry.entry_id
            base = base.join(LedgerEntry, join_on)
            count = count.join(LedgerEntry, join_on)
            conditions.append(LedgerEntry.payment_id == payment_id)

        total = self.session.scalar(count.where(*conditions)) or 0
        items = self.session.scalars(
            base.where(*conditions)
            .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
            .limit(limit)
            .offset(offset)
        )
        return AuditPage(items=list(items), total=total)

    def get(self, audit_id: int) -> AuditLog | None:
        return self.session.get(AuditLog, audit_id)

    def ledger_coverage(self) -> LedgerCoverage:
        """Compare the ledger with the audit log (NFR-5)."""
        audited_exists = (
            select(AuditLog.id).where(AuditLog.ledger_entry_id == LedgerEntry.entry_id).exists()
        )
        total = self.session.scalar(select(func.count()).select_from(LedgerEntry)) or 0
        audited = self.session.scalar(
            select(func.count()).select_from(LedgerEntry).where(audited_exists)
        ) or 0
        missing = list(
            self.session.scalars(
                select(LedgerEntry.entry_id)
                .where(~audited_exists)
                .order_by(LedgerEntry.created_at)
                .limit(MAX_MISSING_IDS)
            )
        )
        percentage = (
            Decimal(100)
            if total == 0
            else (Decimal(audited) * 100 / Decimal(total)).quantize(Decimal("0.01"))
        )
        return LedgerCoverage(total, audited, percentage, missing)
