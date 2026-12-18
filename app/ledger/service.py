import uuid
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.accounts.models import Agent, Wallet
from app.audit.service import AuditService
from app.ledger.models import (
    AVAILABLE,
    CARD,
    CASH,
    CHARGE,
    HELD,
    HOLD,
    HOLD_ACTIVE,
    HOLD_CHARGED,
    HOLD_RELEASE,
    HOLD_RELEASED,
    REFUND,
    TOP_UP,
    TOP_UP_FAILED,
    TOP_UP_SUCCESS,
    Hold,
    LedgerEntry,
    TopUp,
    _now,
)

ZERO = Decimal("0.00")

# Simulated card gateway (no real card data is ever sent or stored): a token decides the result.
DECLINED_TOKENS = {
    "tok_declined": "Card declined by the issuing bank",
    "tok_expired": "Card expired",
    "tok_insufficient": "Insufficient funds on the card",
}


class LedgerError(Exception):
    """Base class for every business-rule failure of the ledger."""


class WalletNotFoundError(LedgerError):
    pass


class AgentNotFoundError(LedgerError):
    pass


class InvalidAmountError(LedgerError):
    pass


class InvalidTopUpError(LedgerError):
    pass


class InsufficientFundsError(LedgerError):
    def __init__(self, available: Decimal, requested: Decimal):
        super().__init__(f"Insufficient funds: available {available}, requested {requested}")
        self.available = available
        self.requested = requested


class DuplicateHoldError(LedgerError):
    """A different hold already exists for this payment."""


class HoldNotFoundError(LedgerError):
    pass


class InvalidHoldStateError(LedgerError):
    pass


class RefundError(LedgerError):
    pass


@dataclass(frozen=True)
class Balance:
    wallet_id: uuid.UUID
    available: Decimal
    held: Decimal


def to_money(value) -> Decimal:
    """Validate an amount: a finite number > 0 with at most 2 decimal places (never rounded)."""
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise InvalidAmountError("Amount is not a number") from None
    if not amount.is_finite():
        raise InvalidAmountError("Amount must be a finite number")
    if amount <= 0:
        raise InvalidAmountError("Amount must be greater than zero")
    if amount.as_tuple().exponent < -2:
        raise InvalidAmountError("Amount can have at most 2 decimal places")
    return amount.quantize(ZERO)


class LedgerService:
    """Wallet balances live ONLY as ledger entries (append-only). Balance = SUM(entries).

    available = money the customer can spend, held = money reserved for a payment in flight.
    Every entry is audited in the same transaction as the entry itself.
    """

    def __init__(self, session: Session):
        self.session = session
        self.audit = AuditService(session)

    # ------------------------------------------------------------------ reads
    def balance(self, wallet_id: uuid.UUID) -> Balance:
        self._wallet(wallet_id)
        return self._balance(wallet_id)

    def history(
        self, wallet_id: uuid.UUID, limit: int = 50, offset: int = 0
    ) -> list[LedgerEntry]:
        """Newest first (US-8)."""
        self._wallet(wallet_id)
        stmt = (
            select(LedgerEntry)
            .where(LedgerEntry.wallet_id == wallet_id)
            .order_by(LedgerEntry.created_at.desc(), LedgerEntry.entry_id.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(self.session.scalars(stmt))

    # ----------------------------------------------------------------- top-up
    def top_up(
        self,
        wallet_id: uuid.UUID,
        amount,
        method: str,
        card_token: str | None = None,
        agent_id: uuid.UUID | None = None,
    ) -> TopUp:
        """Add money to a wallet by simulated CARD or by CASH through an agent (US-4, US-5, US-6).

        A failed card attempt is stored (status FAILED + reason) and changes no balance.
        """
        amount = to_money(amount)
        wallet = self._wallet(wallet_id)
        actor_id = str(wallet.account.customer_id if wallet.account else wallet.agent_id)

        agent = None
        if method == CARD:
            if not card_token:
                raise InvalidTopUpError("card_token is required for a card top-up")
            if agent_id is not None:
                raise InvalidTopUpError("agent_id is only for cash top-ups")
        elif method == CASH:
            if agent_id is None:
                raise InvalidTopUpError("agent_id is required for a cash top-up")
            agent = self.session.get(Agent, agent_id)
            if agent is None:
                raise AgentNotFoundError(str(agent_id))
            actor_id = str(agent.agent_id)  # the agent performs the deposit
        else:
            raise InvalidTopUpError("method must be CARD or CASH")

        top_up = TopUp(wallet_id=wallet_id, agent_id=agent_id, amount=amount, method=method)
        failure = DECLINED_TOKENS.get(card_token) if method == CARD else None
        try:
            if failure:
                top_up.status = TOP_UP_FAILED
                top_up.failure_reason = failure
                self.session.add(top_up)
                self.session.flush()
                self.audit.log(
                    actor_id=actor_id,
                    action="ledger.top_up_failed",
                    entity="top_up",
                    entity_id=str(top_up.top_up_id),
                    reason=failure,
                    metadata={"amount": str(amount), "method": method},
                    commit=False,
                )
            else:
                top_up.status = TOP_UP_SUCCESS
                self.session.add(top_up)
                self.session.flush()
                description = "Card top-up" if method == CARD else f"Cash top-up via agent {agent.name}"
                self._post(
                    wallet_id, AVAILABLE, TOP_UP, amount, description, actor_id, top_up_id=top_up.top_up_id
                )
            self.session.commit()
        except Exception:
            self.session.rollback()
            raise
        return top_up

    # ------------------------------------------------------------------ holds
    def hold(
        self, wallet_id: uuid.UUID, amount, payment_id: uuid.UUID, actor_id: str
    ) -> Hold:
        """Move `amount` from AVAILABLE to HELD for one payment (US-16, US-17).

        The wallet row is locked first (SELECT ... FOR UPDATE), so two simultaneous
        holds on one wallet are checked one after the other and can never overspend.
        Calling again for the same payment with the same wallet and amount returns the
        existing hold and creates nothing (safe retry).
        """
        amount = to_money(amount)
        try:
            self._wallet(wallet_id, lock=True)

            existing = self.session.scalar(select(Hold).where(Hold.payment_id == payment_id))
            if existing is not None:
                if existing.wallet_id == wallet_id and existing.amount == amount:
                    self.session.rollback()
                    return existing
                raise DuplicateHoldError(f"A different hold already exists for payment {payment_id}")

            available = self._balance(wallet_id).available
            if available < amount:
                raise InsufficientFundsError(available, amount)

            hold = Hold(wallet_id=wallet_id, payment_id=payment_id, amount=amount)
            self.session.add(hold)
            self.session.flush()
            note = f"Funds held for payment {payment_id}"
            self._post(wallet_id, AVAILABLE, HOLD, -amount, note, actor_id, payment_id=payment_id)
            self._post(wallet_id, HELD, HOLD, amount, note, actor_id, payment_id=payment_id)
            self.session.commit()
            return hold
        except Exception:
            self.session.rollback()
            raise

    def release(self, hold_id: uuid.UUID, actor_id: str, reason: str = "Payment failed") -> Hold:
        """Give the held money back to AVAILABLE (US-18). Repeating it is a harmless no-op."""
        return self._settle(hold_id, actor_id, HOLD_RELEASED, reason)

    def release_in_transaction(
        self, hold_id: uuid.UUID, actor_id: str, reason: str = "Payment failed"
    ) -> Hold:
        return self._settle(hold_id, actor_id, HOLD_RELEASED, reason, commit=False)

    def charge(self, hold_id: uuid.UUID, actor_id: str, reason: str = "Payment completed") -> Hold:
        """Consume the held money: the payment succeeded (US-18). Repeating it is a no-op."""
        return self._settle(hold_id, actor_id, HOLD_CHARGED, reason)

    def charge_in_transaction(
        self, hold_id: uuid.UUID, actor_id: str, reason: str = "Payment completed"
    ) -> Hold:
        return self._settle(hold_id, actor_id, HOLD_CHARGED, reason, commit=False)

    def _settle(
        self, hold_id: uuid.UUID, actor_id: str, target: str, reason: str, commit: bool = True
    ) -> Hold:
        try:
            hold = self._lock_hold(Hold.hold_id == hold_id, str(hold_id))
            if hold.status == target:
                self.session.rollback()
                return hold  # duplicate callback: nothing new is written
            if hold.status != HOLD_ACTIVE:
                raise InvalidHoldStateError(f"Hold is already {hold.status}, cannot become {target}")

            payment_id = hold.payment_id
            if target == HOLD_RELEASED:
                note = f"Hold released for payment {payment_id}: {reason}"
                self._post(hold.wallet_id, HELD, HOLD_RELEASE, -hold.amount, note, actor_id, payment_id=payment_id)
                self._post(hold.wallet_id, AVAILABLE, HOLD_RELEASE, hold.amount, note, actor_id, payment_id=payment_id)
            else:
                note = f"Payment {payment_id} charged: {reason}"
                self._post(hold.wallet_id, HELD, CHARGE, -hold.amount, note, actor_id, payment_id=payment_id)
            hold.status = target
            hold.released_at = _now()
            if commit:
                self.session.commit()
            return hold
        except Exception:
            self.session.rollback()
            raise

    # ----------------------------------------------------------------- refund
    def refund(self, payment_id: uuid.UUID, amount, actor_id: str, reason: str) -> LedgerEntry:
        """Return money of a CHARGED payment to AVAILABLE (US-23). Total refunds <= charged."""
        try:
            entry = self.refund_in_transaction(payment_id, amount, actor_id, reason)
            self.session.commit()
            return entry
        except Exception:
            self.session.rollback()
            raise

    def refund_in_transaction(
        self, payment_id: uuid.UUID, amount, actor_id: str, reason: str
    ) -> LedgerEntry:
        """Same as refund() but never commits, so the caller can save it together with its own change."""
        amount = to_money(amount)
        hold = self._lock_hold(Hold.payment_id == payment_id, str(payment_id))
        if hold.status != HOLD_CHARGED:
            raise RefundError("Only a charged payment can be refunded")
        refunded = self.refunded_total(payment_id)
        if refunded + amount > hold.amount:
            raise RefundError(
                f"Refund exceeds the charge: charged {hold.amount}, already refunded {refunded}"
            )
        return self._post(
            hold.wallet_id, AVAILABLE, REFUND, amount,
            f"Refund for payment {payment_id}: {reason}", actor_id, payment_id=payment_id,
        )

    def charged_hold(self, payment_id: uuid.UUID, lock: bool = False) -> Hold:
        """The CHARGED hold of a payment, used when a refund is requested.

        With lock=True the hold row is locked (SELECT ... FOR UPDATE) until the caller's
        transaction ends, so two simultaneous refund requests are checked one after the other
        and their total can never exceed the charge (hard case #4 family).
        """
        if lock:
            hold = self._lock_hold(Hold.payment_id == payment_id, str(payment_id))
        else:
            hold = self.session.scalar(select(Hold).where(Hold.payment_id == payment_id))
        if hold is None:
            raise HoldNotFoundError(str(payment_id))
        if hold.status != HOLD_CHARGED:
            raise RefundError("Only a charged payment can be refunded")
        return hold

    def refunded_total(self, payment_id: uuid.UUID) -> Decimal:
        total = self.session.scalar(
            select(func.coalesce(func.sum(LedgerEntry.amount), 0)).where(
                LedgerEntry.payment_id == payment_id, LedgerEntry.entry_type == REFUND
            )
        )
        return Decimal(str(total)).quantize(ZERO)

    # --------------------------------------------------------------- internals
    def _wallet(self, wallet_id: uuid.UUID, lock: bool = False) -> Wallet:
        stmt = select(Wallet).where(Wallet.wallet_id == wallet_id)
        if lock:
            stmt = stmt.with_for_update()
        wallet = self.session.scalar(stmt)
        if wallet is None:
            raise WalletNotFoundError(str(wallet_id))
        return wallet

    def _lock_hold(self, condition, label: str) -> Hold:
        stmt = (
            select(Hold)
            .where(condition)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        hold = self.session.scalar(stmt)
        if hold is None:
            raise HoldNotFoundError(label)
        return hold

    def _balance(self, wallet_id: uuid.UUID) -> Balance:
        rows = self.session.execute(
            select(LedgerEntry.balance_type, func.sum(LedgerEntry.amount))
            .where(LedgerEntry.wallet_id == wallet_id)
            .group_by(LedgerEntry.balance_type)
        ).all()
        totals = {kind: Decimal(str(total)).quantize(ZERO) for kind, total in rows}
        return Balance(wallet_id, totals.get(AVAILABLE, ZERO), totals.get(HELD, ZERO))

    def _post(
        self,
        wallet_id: uuid.UUID,
        balance_type: str,
        entry_type: str,
        amount: Decimal,
        description: str,
        actor_id: str,
        payment_id: uuid.UUID | None = None,
        top_up_id: uuid.UUID | None = None,
    ) -> LedgerEntry:
        """The only place that writes a ledger entry, so every entry gets an audit record."""
        entry = LedgerEntry(
            wallet_id=wallet_id,
            payment_id=payment_id,
            top_up_id=top_up_id,
            balance_type=balance_type,
            entry_type=entry_type,
            amount=amount,
            description=description,
            created_at=_now(),
        )
        self.session.add(entry)
        self.session.flush()
        self.audit.log(
            actor_id=actor_id,
            action=f"ledger.{entry_type.lower()}",
            entity="ledger_entry",
            entity_id=str(entry.entry_id),
            reason=description,
            metadata={"wallet_id": str(wallet_id), "balance_type": balance_type, "amount": str(amount)},
            commit=False,
            ledger_entry_id=entry.entry_id,  # NFR-5: the link the coverage check relies on
        )
        return entry
