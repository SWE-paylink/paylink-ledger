"""Hard case #4: simultaneous payments must never spend the same money twice.

Needs a real PostgreSQL (row locks); skipped automatically when TEST_DATABASE_URL is unset.
"""
import uuid
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

from sqlalchemy import func, select

from app.accounts.service import AccountService
from app.ledger.models import AVAILABLE, LedgerEntry
from app.ledger.service import InsufficientFundsError, LedgerService


def test_concurrent_holds_never_overspend(pg_session_factory):
    with pg_session_factory() as setup:
        wallet_id = AccountService(setup).register("Race", "01055556666").wallet.wallet_id
        LedgerService(setup).top_up(wallet_id, "100.00", "CARD", card_token="tok_visa")

    def try_hold(_):
        with pg_session_factory() as db:  # every request has its own session, like the API
            try:
                LedgerService(db).hold(wallet_id, "30.00", uuid.uuid4(), actor_id="payments")
                return "ok"
            except InsufficientFundsError:
                return "refused"

    with ThreadPoolExecutor(max_workers=10) as pool:
        results = list(pool.map(try_hold, range(10)))

    # 100.00 / 30.00 -> exactly 3 holds fit, the other 7 are refused
    assert results.count("ok") == 3
    assert results.count("refused") == 7
    with pg_session_factory() as check:
        balance = LedgerService(check).balance(wallet_id)
        assert (balance.available, balance.held) == (Decimal("10.00"), Decimal("90.00"))


def test_concurrent_holds_for_one_payment_create_one_hold(pg_session_factory):
    with pg_session_factory() as setup:
        wallet_id = AccountService(setup).register("Dup", "01077778888").wallet.wallet_id
        LedgerService(setup).top_up(wallet_id, "100.00", "CARD", card_token="tok_visa")
    payment = uuid.uuid4()

    def hold_same(_):
        with pg_session_factory() as db:
            return LedgerService(db).hold(wallet_id, "40.00", payment, actor_id="payments").hold_id

    with ThreadPoolExecutor(max_workers=8) as pool:
        hold_ids = set(pool.map(hold_same, range(8)))

    assert len(hold_ids) == 1
    with pg_session_factory() as check:
        assert LedgerService(check).balance(wallet_id).held == Decimal("40.00")


def test_concurrent_charges_of_one_hold_charge_once(pg_session_factory):
    with pg_session_factory() as setup:
        wallet_id = AccountService(setup).register("Chg", "01033334444").wallet.wallet_id
        ledger = LedgerService(setup)
        ledger.top_up(wallet_id, "100.00", "CARD", card_token="tok_visa")
        hold_id = ledger.hold(wallet_id, "60.00", uuid.uuid4(), actor_id="payments").hold_id

    def charge(_):
        with pg_session_factory() as db:
            LedgerService(db).charge(hold_id, actor_id="payments")

    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(charge, range(6)))

    with pg_session_factory() as check:
        balance = LedgerService(check).balance(wallet_id)
        assert (balance.available, balance.held) == (Decimal("40.00"), Decimal("0.00"))
        charges = check.scalar(
            select(func.count()).select_from(LedgerEntry).where(LedgerEntry.entry_type == "CHARGE")
        )
        assert charges == 1
        assert check.scalar(
            select(func.sum(LedgerEntry.amount)).where(LedgerEntry.balance_type == AVAILABLE)
        ) == Decimal("40.00")
