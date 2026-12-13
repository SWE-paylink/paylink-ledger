import uuid
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from app.accounts.service import AccountService, AgentService
from app.audit.models import AuditLog
from app.ledger.models import (
    Hold,
    ImmutableLedgerError,
    LedgerEntry,
    TopUp,
)
from app.ledger.service import (
    AgentNotFoundError,
    DuplicateHoldError,
    HoldNotFoundError,
    InsufficientFundsError,
    InvalidAmountError,
    InvalidHoldStateError,
    InvalidTopUpError,
    LedgerService,
    RefundError,
    WalletNotFoundError,
)

D = Decimal


@pytest.fixture
def wallet_id(session):
    account = AccountService(session).register("Youssef", "01012345678")
    return account.wallet.wallet_id


@pytest.fixture
def ledger(session):
    return LedgerService(session)


@pytest.fixture
def funded(ledger, wallet_id):
    """A wallet with 500.00 available."""
    ledger.top_up(wallet_id, "500.00", "CARD", card_token="tok_visa")
    return wallet_id


# ------------------------------------------------------------------ amounts
@pytest.mark.parametrize("bad", [0, -5, "abc", "10.005", "NaN", "Infinity"])
def test_bad_amounts_are_rejected(ledger, wallet_id, bad):
    with pytest.raises(InvalidAmountError):
        ledger.top_up(wallet_id, bad, "CARD", card_token="tok_visa")


def test_new_wallet_is_empty(ledger, wallet_id):
    balance = ledger.balance(wallet_id)
    assert (balance.available, balance.held) == (D("0.00"), D("0.00"))


def test_unknown_wallet(ledger):
    with pytest.raises(WalletNotFoundError):
        ledger.balance(uuid.uuid4())


# ------------------------------------------------------------------ top-up
def test_card_top_up_increases_available(ledger, wallet_id):
    top_up = ledger.top_up(wallet_id, "250.50", "CARD", card_token="tok_visa")
    assert top_up.status == "SUCCESS"
    assert ledger.balance(wallet_id).available == D("250.50")


def test_declined_card_is_recorded_and_changes_nothing(session, ledger, wallet_id):
    top_up = ledger.top_up(wallet_id, "100", "CARD", card_token="tok_declined")
    assert top_up.status == "FAILED"
    assert top_up.failure_reason == "Card declined by the issuing bank"
    assert ledger.balance(wallet_id).available == D("0.00")
    assert session.scalar(select(func.count()).select_from(LedgerEntry)) == 0
    assert session.scalar(select(func.count()).select_from(TopUp)) == 1


def test_card_top_up_needs_token_and_no_agent(ledger, wallet_id):
    with pytest.raises(InvalidTopUpError):
        ledger.top_up(wallet_id, "10", "CARD")
    agent_id = uuid.uuid4()
    with pytest.raises(InvalidTopUpError):
        ledger.top_up(wallet_id, "10", "CARD", card_token="tok_visa", agent_id=agent_id)


def test_cash_top_up_via_agent_shows_the_agent_in_history(session, ledger, wallet_id):
    agent = AgentService(session).create("Hassan Kiosk", "01099998888", actor_id="admin")
    ledger.top_up(wallet_id, "200", "CASH", agent_id=agent.agent_id)
    entry = ledger.history(wallet_id)[0]
    assert ledger.balance(wallet_id).available == D("200.00")
    assert "Hassan Kiosk" in entry.description
    assert entry.top_up_id is not None


def test_cash_top_up_errors(session, ledger, wallet_id):
    with pytest.raises(InvalidTopUpError):
        ledger.top_up(wallet_id, "10", "CASH")
    with pytest.raises(AgentNotFoundError):
        ledger.top_up(wallet_id, "10", "CASH", agent_id=uuid.uuid4())
    with pytest.raises(InvalidTopUpError):
        ledger.top_up(wallet_id, "10", "BITCOIN")


# ------------------------------------------------------------------- holds
def test_hold_moves_money_from_available_to_held(ledger, funded):
    payment = uuid.uuid4()
    hold = ledger.hold(funded, "120.00", payment, actor_id="payments")
    balance = ledger.balance(funded)
    assert (balance.available, balance.held) == (D("380.00"), D("120.00"))
    assert hold.status == "ACTIVE"


def test_hold_cannot_exceed_available(ledger, funded):
    with pytest.raises(InsufficientFundsError) as err:
        ledger.hold(funded, "500.01", uuid.uuid4(), actor_id="payments")
    assert err.value.available == D("500.00")
    assert ledger.balance(funded).held == D("0.00")


def test_hold_of_exactly_the_available_amount_is_allowed(ledger, funded):
    ledger.hold(funded, "500.00", uuid.uuid4(), actor_id="payments")
    assert ledger.balance(funded).available == D("0.00")


def test_hold_is_idempotent_for_the_same_payment(session, ledger, funded):
    payment = uuid.uuid4()
    first = ledger.hold(funded, "100", payment, actor_id="payments")
    second = ledger.hold(funded, "100", payment, actor_id="payments")
    assert first.hold_id == second.hold_id
    assert ledger.balance(funded).held == D("100.00")
    assert session.scalar(select(func.count()).select_from(Hold)) == 1


def test_second_different_hold_for_one_payment_is_refused(ledger, funded):
    payment = uuid.uuid4()
    ledger.hold(funded, "100", payment, actor_id="payments")
    with pytest.raises(DuplicateHoldError):
        ledger.hold(funded, "50", payment, actor_id="payments")


def test_release_returns_money_to_available(ledger, funded):
    hold = ledger.hold(funded, "100", uuid.uuid4(), actor_id="payments")
    ledger.release(hold.hold_id, actor_id="payments", reason="Biller timeout")
    balance = ledger.balance(funded)
    assert (balance.available, balance.held) == (D("500.00"), D("0.00"))
    assert hold.status == "RELEASED"


def test_charge_consumes_the_held_money(ledger, funded):
    hold = ledger.hold(funded, "100", uuid.uuid4(), actor_id="payments")
    ledger.charge(hold.hold_id, actor_id="payments")
    balance = ledger.balance(funded)
    assert (balance.available, balance.held) == (D("400.00"), D("0.00"))
    assert hold.status == "CHARGED"


def test_repeated_settlement_writes_nothing_new(session, ledger, funded):
    hold = ledger.hold(funded, "100", uuid.uuid4(), actor_id="payments")
    ledger.charge(hold.hold_id, actor_id="payments")
    entries = session.scalar(select(func.count()).select_from(LedgerEntry))
    ledger.charge(hold.hold_id, actor_id="payments")  # duplicate callback
    assert session.scalar(select(func.count()).select_from(LedgerEntry)) == entries
    assert ledger.balance(funded).available == D("400.00")


def test_charged_hold_cannot_be_released_and_vice_versa(ledger, funded):
    charged = ledger.hold(funded, "100", uuid.uuid4(), actor_id="payments")
    ledger.charge(charged.hold_id, actor_id="payments")
    with pytest.raises(InvalidHoldStateError):
        ledger.release(charged.hold_id, actor_id="payments")

    released = ledger.hold(funded, "50", uuid.uuid4(), actor_id="payments")
    ledger.release(released.hold_id, actor_id="payments")
    with pytest.raises(InvalidHoldStateError):
        ledger.charge(released.hold_id, actor_id="payments")


def test_unknown_hold(ledger):
    with pytest.raises(HoldNotFoundError):
        ledger.release(uuid.uuid4(), actor_id="payments")


# ------------------------------------------------------------------ refund
def test_refund_returns_money_and_is_capped_by_the_charge(ledger, funded):
    payment = uuid.uuid4()
    hold = ledger.hold(funded, "100", payment, actor_id="payments")
    ledger.charge(hold.hold_id, actor_id="payments")

    ledger.refund(payment, "40", actor_id="admin", reason="Wrong biller")
    assert ledger.balance(funded).available == D("440.00")

    ledger.refund(payment, "60", actor_id="admin", reason="Rest")
    assert ledger.balance(funded).available == D("500.00")
    with pytest.raises(RefundError):
        ledger.refund(payment, "0.01", actor_id="admin", reason="Too much")


def test_only_charged_payments_can_be_refunded(ledger, funded):
    payment = uuid.uuid4()
    ledger.hold(funded, "100", payment, actor_id="payments")  # still ACTIVE
    with pytest.raises(RefundError):
        ledger.refund(payment, "10", actor_id="admin", reason="x")
    with pytest.raises(HoldNotFoundError):
        ledger.refund(uuid.uuid4(), "10", actor_id="admin", reason="x")


# ------------------------------------------------- history, audit, immutability
def test_history_is_newest_first_and_balance_equals_sum(session, ledger, funded):
    hold = ledger.hold(funded, "100", uuid.uuid4(), actor_id="payments")
    ledger.charge(hold.hold_id, actor_id="payments")
    history = ledger.history(funded)
    assert history[0].entry_type == "CHARGE"
    assert history[-1].entry_type == "TOP_UP"
    total = sum(e.amount for e in history)
    balance = ledger.balance(funded)
    assert total == balance.available + balance.held


def test_every_ledger_entry_has_its_own_audit_record(session, ledger, funded):
    payment = uuid.uuid4()
    hold = ledger.hold(funded, "100", payment, actor_id="payments")
    ledger.charge(hold.hold_id, actor_id="payments")
    ledger.refund(payment, "30", actor_id="admin", reason="Partial")

    entry_ids = {str(e) for e in session.scalars(select(LedgerEntry.entry_id))}
    audited = set(
        session.scalars(select(AuditLog.entity_id).where(AuditLog.entity == "ledger_entry"))
    )
    assert entry_ids and entry_ids == audited


def test_failed_top_up_is_audited(session, ledger, wallet_id):
    ledger.top_up(wallet_id, "100", "CARD", card_token="tok_expired")
    actions = list(session.scalars(select(AuditLog.action)))
    assert "ledger.top_up_failed" in actions


def test_ledger_entries_cannot_be_changed_or_deleted(session, ledger, funded):
    entry = ledger.history(funded)[0]
    entry.amount = D("999.00")
    with pytest.raises(ImmutableLedgerError):
        session.flush()
    session.rollback()

    entry = ledger.history(funded)[0]
    session.delete(entry)
    with pytest.raises(ImmutableLedgerError):
        session.flush()
    session.rollback()
