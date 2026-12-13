"""Hard case #4 (brief 2.7): two payments from one wallet arrive at the same moment and the
balance covers only one. One succeeds, the other is Rejected, the balance never goes negative.

Stage 7 extends the three basic tests of stage 3 (test_ledger_concurrency.py) with:
  * true simultaneity (threads released together by a barrier), repeated many rounds
  * many wallets in parallel
  * release vs charge, refund vs refund, refund request vs refund request, approve vs approve
  * the NFR-1 / NFR-5 invariants checked after every scenario

Needs a real PostgreSQL (row locks); skipped automatically when TEST_DATABASE_URL is unset.
"""
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

from sqlalchemy import func, select

from app.accounts.service import AccountService
from app.audit.service import AuditService
from app.ledger.models import AVAILABLE, CHARGE, HELD, REFUND, LedgerEntry, RefundRequest
from app.ledger.refunds import RefundRequestService
from app.ledger.service import (
    InsufficientFundsError,
    InvalidHoldStateError,
    LedgerService,
    RefundError,
)

ZERO = Decimal("0.00")


# ------------------------------------------------------------------ helpers
def make_wallet(factory, name: str, phone: str, balance: str = "100.00") -> uuid.UUID:
    with factory() as db:
        wallet_id = AccountService(db).register(name, phone).wallet.wallet_id
        LedgerService(db).top_up(wallet_id, balance, "CARD", card_token="tok_visa")
    return wallet_id


def run_together(factory, jobs: int, action):
    """Run `action(db, i)` in `jobs` threads that all start at the same instant."""
    barrier = threading.Barrier(jobs)

    def worker(i):
        with factory() as db:  # one session per request, like the API
            barrier.wait(timeout=10)
            try:
                return action(db, i)
            except Exception as exc:  # noqa: BLE001  (we count the business errors)
                return exc

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        return list(pool.map(worker, range(jobs)))


def assert_invariants(factory):
    """NFR-1 (no negative balance, no double charge) and NFR-5 (every entry audited)."""
    with factory() as db:
        rows = db.execute(
            select(LedgerEntry.wallet_id, LedgerEntry.balance_type, func.sum(LedgerEntry.amount))
            .group_by(LedgerEntry.wallet_id, LedgerEntry.balance_type)
        ).all()
        for wallet_id, kind, total in rows:
            assert total >= 0, f"wallet {wallet_id} has a negative {kind} balance: {total}"
        coverage = AuditService(db).ledger_coverage()
        assert coverage.percentage == Decimal("100.00"), coverage.missing_entry_ids
        duplicate_charges = db.execute(
            select(LedgerEntry.payment_id)
            .where(LedgerEntry.entry_type == CHARGE)
            .group_by(LedgerEntry.payment_id)
            .having(func.count() > 1)
        ).all()
        assert duplicate_charges == []


# ------------------------------------------------------- the hard case itself
def test_two_simultaneous_payments_balance_covers_one(pg_session_factory):
    """Exactly the sentence of the brief: balance 100.00, two payments of 80.00 at once."""
    for round_no in range(15):  # races are probabilistic, so repeat with a fresh wallet
        wallet_id = make_wallet(pg_session_factory, f"Race{round_no}", f"0100000{round_no:04d}")

        results = run_together(
            pg_session_factory,
            2,
            lambda db, _: LedgerService(db).hold(wallet_id, "80.00", uuid.uuid4(), "payments"),
        )

        refused = [r for r in results if isinstance(r, InsufficientFundsError)]
        accepted = [r for r in results if not isinstance(r, Exception)]
        assert len(accepted) == 1 and len(refused) == 1, results
        with pg_session_factory() as check:
            balance = LedgerService(check).balance(wallet_id)
            assert (balance.available, balance.held) == (Decimal("20.00"), Decimal("80.00"))
    assert_invariants(pg_session_factory)


def test_many_wallets_in_parallel_never_go_negative(pg_session_factory):
    wallets = [make_wallet(pg_session_factory, f"W{i}", f"0111000{i:04d}") for i in range(5)]
    jobs = []  # 5 wallets x 4 attempts of 40.00 on 100.00 -> exactly 2 succeed per wallet
    for wallet_id in wallets:
        jobs += [wallet_id] * 4

    results = run_together(
        pg_session_factory,
        len(jobs),
        lambda db, i: LedgerService(db).hold(jobs[i], "40.00", uuid.uuid4(), "payments"),
    )

    assert sum(1 for r in results if not isinstance(r, Exception)) == 10
    assert sum(1 for r in results if isinstance(r, InsufficientFundsError)) == 10
    with pg_session_factory() as check:
        for wallet_id in wallets:
            balance = LedgerService(check).balance(wallet_id)
            assert (balance.available, balance.held) == (Decimal("20.00"), Decimal("80.00"))
    assert_invariants(pg_session_factory)


def test_top_ups_and_holds_at_the_same_time_stay_consistent(pg_session_factory):
    wallet_id = make_wallet(pg_session_factory, "Mix", "01222220001", balance="50.00")

    def action(db, i):
        service = LedgerService(db)
        if i % 2 == 0:
            return service.top_up(wallet_id, "10.00", "CARD", card_token="tok_visa")
        return service.hold(wallet_id, "10.00", uuid.uuid4(), "payments")

    results = run_together(pg_session_factory, 20, action)

    # holds that were refused did not have the money yet; whatever happened, the books balance
    holds_ok = sum(1 for i, r in enumerate(results) if i % 2 == 1 and not isinstance(r, Exception))
    assert all(isinstance(r, InsufficientFundsError) for r in results if isinstance(r, Exception))
    with pg_session_factory() as check:
        balance = LedgerService(check).balance(wallet_id)
        assert balance.held == Decimal(holds_ok) * 10
        assert balance.available + balance.held == Decimal("50.00") + 10 * Decimal("10.00")
    assert_invariants(pg_session_factory)


# --------------------------------------------------- settle / refund races
def _charged_payment(factory, phone: str, hold_amount: str = "60.00"):
    wallet_id = make_wallet(factory, "Chg", phone)
    payment_id = uuid.uuid4()
    with factory() as db:
        ledger = LedgerService(db)
        hold = ledger.hold(wallet_id, hold_amount, payment_id, "payments")
        ledger.charge(hold.hold_id, "payments")
    return wallet_id, payment_id


def test_release_and_charge_of_one_hold_at_once_only_one_wins(pg_session_factory):
    wallet_id = make_wallet(pg_session_factory, "RvC", "01333330001")
    with pg_session_factory() as db:
        hold_id = LedgerService(db).hold(wallet_id, "60.00", uuid.uuid4(), "payments").hold_id

    def action(db, i):
        service = LedgerService(db)
        return service.release(hold_id, "payments") if i == 0 else service.charge(hold_id, "payments")

    results = run_together(pg_session_factory, 2, action)

    assert sum(1 for r in results if isinstance(r, InvalidHoldStateError)) == 1
    with pg_session_factory() as check:
        balance = LedgerService(check).balance(wallet_id)
        assert balance.held == ZERO
        assert balance.available in (Decimal("100.00"), Decimal("40.00"))  # released or charged
    assert_invariants(pg_session_factory)


def test_simultaneous_full_refunds_refund_only_once(pg_session_factory):
    wallet_id, payment_id = _charged_payment(pg_session_factory, "01444440001")

    results = run_together(
        pg_session_factory,
        5,
        lambda db, _: LedgerService(db).refund(payment_id, "60.00", "support", "double click"),
    )

    assert sum(1 for r in results if isinstance(r, RefundError)) == 4
    with pg_session_factory() as check:
        refunds = check.scalar(
            select(func.count()).select_from(LedgerEntry).where(LedgerEntry.entry_type == REFUND)
        )
        assert refunds == 1
        assert LedgerService(check).balance(wallet_id).available == Decimal("100.00")
    assert_invariants(pg_session_factory)


def test_simultaneous_refund_requests_never_exceed_the_charge(pg_session_factory):
    """5 customers' clicks of 30.00 on a 60.00 charge: only 2 requests may be accepted."""
    _, payment_id = _charged_payment(pg_session_factory, "01555550001")

    results = run_together(
        pg_session_factory,
        5,
        lambda db, _: RefundRequestService(db).request(payment_id, "30.00", "wrong bill", "cust"),
    )

    accepted = [r for r in results if not isinstance(r, Exception)]
    assert len(accepted) == 2, results
    assert all(isinstance(r, RefundError) for r in results if isinstance(r, Exception))
    with pg_session_factory() as check:
        pending = check.scalar(
            select(func.coalesce(func.sum(RefundRequest.amount), 0)).where(
                RefundRequest.payment_id == payment_id
            )
        )
        assert pending <= Decimal("60.00")


def test_simultaneous_approvals_of_one_request_refund_once(pg_session_factory):
    wallet_id, payment_id = _charged_payment(pg_session_factory, "01666660001")
    with pg_session_factory() as db:
        refund_id = RefundRequestService(db).request(payment_id, "25.00", "wrong", "cust").refund_id

    results = run_together(
        pg_session_factory,
        5,
        lambda db, _: RefundRequestService(db).approve(refund_id, "support"),
    )

    assert not [r for r in results if isinstance(r, Exception)], results  # duplicates are no-ops
    with pg_session_factory() as check:
        assert LedgerService(check).refunded_total(payment_id) == Decimal("25.00")
        assert LedgerService(check).balance(wallet_id).available == Decimal("65.00")
    assert_invariants(pg_session_factory)


def test_held_and_available_are_the_only_balance_buckets(pg_session_factory):
    """Safety net for the helper above: it would miss a third bucket silently."""
    make_wallet(pg_session_factory, "Buckets", "01777770001")
    with pg_session_factory() as check:
        kinds = set(check.scalars(select(LedgerEntry.balance_type).distinct()))
    assert kinds <= {AVAILABLE, HELD}
