"""Persistence models for biller-integration callback receipts."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, DateTime, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


def _now() -> datetime:
    return datetime.now(timezone.utc)


class TopUpNetCallbackReceipt(Base):
    """A durable idempotency receipt for the one final callback per TopUpNet payment.

    ``paylink_reference`` is the idempotency key because the mock/contract currently
    guarantees one terminal result per PayLink payment. A duplicate delivery must
    not run the payment/ledger handler again.
    """

    __tablename__ = "topupnet_callback_receipts"
    __table_args__ = (
        UniqueConstraint(
            "paylink_reference",
            name="uq_topupnet_callback_receipts_paylink_reference",
        ),
        CheckConstraint(
            "callback_status IN ('SUCCESS', 'FAILURE')",
            name="ck_topupnet_callback_receipt_status",
        ),
        CheckConstraint(
            "duplicate_count >= 0 AND conflicting_duplicate_count >= 0",
            name="ck_topupnet_callback_duplicate_counts_nonnegative",
        ),
    )

    receipt_id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, default=uuid.uuid4
    )
    paylink_reference: Mapped[str] = mapped_column(String(100), nullable=False)
    biller_transaction_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    callback_status: Mapped[str] = mapped_column(String(20), nullable=False)
    payload_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    duplicate_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    conflicting_duplicate_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0
    )
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )
    last_duplicate_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
