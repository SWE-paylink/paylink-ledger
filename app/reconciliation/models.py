"""Persistence models for settlement reconciliation runs."""

import uuid
from datetime import date, datetime, timezone

from sqlalchemy import Date, DateTime, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


def _now() -> datetime:
    return datetime.now(timezone.utc)


class ReconciliationReport(Base):
    __tablename__ = "reconciliation_reports"

    report_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    biller_name: Mapped[str] = mapped_column(String(150), nullable=False)
    file_day: Mapped[date] = mapped_column(Date, nullable=False)
    matched_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    discrepancy_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    applied_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )


class ReconciliationItemRecord(Base):
    __tablename__ = "reconciliation_items"

    item_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    report_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("reconciliation_reports.report_id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    reference: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String(50), nullable=False)
    payment_status: Mapped[str | None] = mapped_column(String(30), nullable=True)
    record_status: Mapped[str | None] = mapped_column(String(30), nullable=True)
    proposed_status: Mapped[str | None] = mapped_column(String(30), nullable=True)
    applied: Mapped[bool] = mapped_column(nullable=False, default=False)
    note: Mapped[str] = mapped_column(Text, nullable=False, default="")
