import uuid
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    Uuid,
    event,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base

# --- ledger vocabulary -------------------------------------------------------
AVAILABLE = "AVAILABLE"
HELD = "HELD"

TOP_UP = "TOP_UP"
HOLD = "HOLD"
HOLD_RELEASE = "HOLD_RELEASE"
CHARGE = "CHARGE"
REFUND = "REFUND"

# --- top-up vocabulary -------------------------------------------------------
CARD = "CARD"
CASH = "CASH"
TOP_UP_SUCCESS = "SUCCESS"
TOP_UP_FAILED = "FAILED"

# --- refund request vocabulary ------------------------------------------------
REFUND_PENDING = "PENDING"
REFUND_APPROVED = "APPROVED"
REFUND_REJECTED = "REJECTED"

# --- hold vocabulary ---------------------------------------------------------
HOLD_ACTIVE = "ACTIVE"
HOLD_RELEASED = "RELEASED"
HOLD_CHARGED = "CHARGED"

Money = Numeric(18, 2)


def _now() -> datetime:
    return datetime.now(timezone.utc)


class TopUp(Base):
    __tablename__ = "top_ups"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_top_ups_amount_positive"),
        CheckConstraint("method IN ('CARD', 'CASH')", name="ck_top_ups_method"),
        CheckConstraint("status IN ('SUCCESS', 'FAILED')", name="ck_top_ups_status"),
    )

    top_up_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    wallet_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("wallets.wallet_id"), nullable=False, index=True
    )
    agent_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("agents.agent_id"), nullable=True
    )
    amount: Mapped[Decimal] = mapped_column(Money, nullable=False)
    method: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    failure_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )


class LedgerEntry(Base):
    """One signed, immutable movement in one balance bucket (AVAILABLE or HELD)."""

    __tablename__ = "ledger_entries"
    __table_args__ = (
        CheckConstraint("amount <> 0", name="ck_ledger_amount_nonzero"),
        CheckConstraint("balance_type IN ('AVAILABLE', 'HELD')", name="ck_ledger_balance_type"),
        CheckConstraint(
            "entry_type IN ('TOP_UP', 'HOLD', 'HOLD_RELEASE', 'CHARGE', 'REFUND')",
            name="ck_ledger_entry_type",
        ),
        Index("ix_ledger_wallet_created", "wallet_id", "created_at"),
    )

    entry_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    wallet_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("wallets.wallet_id"), nullable=False
    )
    # FK added when Person 2 / Person 3 create the payments and commissions tables.
    payment_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True, index=True)
    top_up_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("top_ups.top_up_id"), nullable=True
    )
    commission_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    balance_type: Mapped[str] = mapped_column(String(20), nullable=False)
    entry_type: Mapped[str] = mapped_column(String(30), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Money, nullable=False)
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )


class Hold(Base):
    __tablename__ = "holds"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_holds_amount_positive"),
        CheckConstraint("status IN ('ACTIVE', 'RELEASED', 'CHARGED')", name="ck_holds_status"),
    )

    hold_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    # ER has no wallet_id here; added so a hold can be settled without the payments table.
    wallet_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("wallets.wallet_id"), nullable=False
    )
    # One hold per payment. FK to payments is added when Person 2 creates that table.
    payment_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False, unique=True)
    amount: Mapped[Decimal] = mapped_column(Money, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default=HOLD_ACTIVE)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )
    released_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class RefundRequest(Base):
    """A customer asks to get money back for a CHARGED payment; support approves or rejects (FR-27)."""

    __tablename__ = "refund_requests"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_refund_requests_amount_positive"),
        CheckConstraint(
            "status IN ('PENDING', 'APPROVED', 'REJECTED')", name="ck_refund_requests_status"
        ),
    )

    refund_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    # No FK until Person 2 creates the payments table (same as holds.payment_id).
    payment_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False, index=True)
    wallet_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("wallets.wallet_id"), nullable=False
    )
    amount: Mapped[Decimal] = mapped_column(Money, nullable=False)
    reason: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default=REFUND_PENDING)
    requested_by: Mapped[str] = mapped_column(String(100), nullable=False)
    decided_by: Mapped[str | None] = mapped_column(String(100), nullable=True)
    decision_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ImmutableLedgerError(Exception):
    """Ledger entries can only be inserted, never changed or deleted."""


@event.listens_for(LedgerEntry, "before_update")
def _block_update(mapper, connection, target):
    raise ImmutableLedgerError("ledger entries are immutable")


@event.listens_for(LedgerEntry, "before_delete")
def _block_delete(mapper, connection, target):
    raise ImmutableLedgerError("ledger entries are immutable")
