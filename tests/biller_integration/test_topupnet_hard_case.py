"""Hard Case #6: a duplicate TopUpNet callback must settle a payment once."""

import uuid
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from threading import Barrier, Lock

import pytest
from sqlalchemy import func, select

from app.accounts.service import AccountService
from app.biller_integration.callback_idempotency import (
    process_topupnet_callback_once,
)
from app.biller_integration.schemas.biller_responses import BillerResponse, BillerStatus
from app.ledger.models import CHARGE, LedgerEntry
from app.ledger.service import LedgerService
from app.biller_integration.models import TopUpNetCallbackReceipt


def test_duplicate_topupnet_success_callback_charges_ledger_once(session) -> None:
    account = AccountService(session).register("Hard Case 6", "01066660006")
    wallet_id = account.wallet.wallet_id
    payment_id = uuid.uuid4()

    ledger = LedgerService(session)
    ledger.top_up(wallet_id, "200.00", "CARD", card_token="tok_visa")
    hold = ledger.hold(wallet_id, "100.00", payment_id, actor_id="payments")

    callback = BillerResponse(
        status=BillerStatus.SUCCESS,
        message="TopUpNet payment completed",
        transaction_id="TOP-HC6-001",
        biller_reference="TOPUPNET-MOCK",
        paylink_reference="PL-HC6-001",
    )
    applied_callbacks: list[str] = []

    def apply_success(response: BillerResponse) -> None:
        applied_callbacks.append(response.paylink_reference or "")
        LedgerService(session).charge(
            hold.hold_id,
            actor_id="topupnet-callback",
            reason="TopUpNet confirmed payment",
        )

    first_result = process_topupnet_callback_once(session, callback, apply_success)
    second_result = process_topupnet_callback_once(session, callback, apply_success)

    assert first_result is True
    assert second_result is False
    assert applied_callbacks == ["PL-HC6-001"]

    # The wallet was charged once: the held balance is empty and there is exactly
    # one CHARGE entry for this payment, even though the callback arrived twice.
    assert ledger.balance(wallet_id).available == Decimal("100.00")
    assert ledger.balance(wallet_id).held == Decimal("0.00")
    assert (
        session.scalar(
            select(func.count()).select_from(LedgerEntry).where(
                LedgerEntry.payment_id == payment_id,
                LedgerEntry.entry_type == CHARGE,
            )
        )
        == 1
    )
    assert hold.status == "CHARGED"

    receipt = session.scalar(
        select(TopUpNetCallbackReceipt).where(
            TopUpNetCallbackReceipt.paylink_reference == "PL-HC6-001"
        )
    )
    assert receipt is not None
    assert receipt.duplicate_count == 1
    assert receipt.conflicting_duplicate_count == 0


def test_topupnet_callback_guard_rejects_missing_reference(session) -> None:
    callback = BillerResponse(
        status=BillerStatus.SUCCESS,
        message="success",
        transaction_id="TOP-NO-REF",
    )

    with pytest.raises(ValueError, match="paylink_reference is required"):
        process_topupnet_callback_once(session, callback, lambda response: None)


def test_conflicting_duplicate_topupnet_callback_is_not_applied(session) -> None:
    first_callback = BillerResponse(
        status=BillerStatus.SUCCESS,
        message="TopUpNet payment completed",
        transaction_id="TOP-HC6-002",
        paylink_reference="PL-HC6-002",
    )
    conflicting_callback = BillerResponse(
        status=BillerStatus.FAILURE,
        message="Conflicting late failure",
        transaction_id="TOP-HC6-002",
        paylink_reference="PL-HC6-002",
    )
    applied_statuses: list[BillerStatus] = []

    def handler(response: BillerResponse) -> None:
        applied_statuses.append(response.status)

    assert process_topupnet_callback_once(session, first_callback, handler) is True
    assert process_topupnet_callback_once(session, conflicting_callback, handler) is False
    assert applied_statuses == [BillerStatus.SUCCESS]

    receipt = session.scalar(
        select(TopUpNetCallbackReceipt).where(
            TopUpNetCallbackReceipt.paylink_reference == "PL-HC6-002"
        )
    )
    assert receipt is not None
    assert receipt.duplicate_count == 1
    assert receipt.conflicting_duplicate_count == 1


def test_topupnet_callback_handler_failure_rolls_back_receipt(session) -> None:
    callback = BillerResponse(
        status=BillerStatus.SUCCESS,
        message="TopUpNet payment completed",
        transaction_id="TOP-HC6-003",
        paylink_reference="PL-HC6-003",
    )

    def failed_handler(response: BillerResponse) -> None:
        raise RuntimeError("Simulated Payment Processing failure")

    with pytest.raises(RuntimeError, match="Simulated Payment Processing failure"):
        process_topupnet_callback_once(session, callback, failed_handler)

    receipt = session.scalar(
        select(TopUpNetCallbackReceipt).where(
            TopUpNetCallbackReceipt.paylink_reference == "PL-HC6-003"
        )
    )
    assert receipt is None


def test_concurrent_duplicate_topupnet_callbacks_charge_once(pg_session_factory) -> None:
    """The UNIQUE receipt key also protects concurrent app workers on PostgreSQL."""
    setup_session = pg_session_factory()
    try:
        account = AccountService(setup_session).register(
            "Concurrent HC6", "01066660007"
        )
        wallet_id = account.wallet.wallet_id
        payment_id = uuid.uuid4()
        ledger = LedgerService(setup_session)
        ledger.top_up(wallet_id, "200.00", "CARD", card_token="tok_visa")
        hold = ledger.hold(wallet_id, "100.00", payment_id, actor_id="payments")
        hold_id = hold.hold_id
    finally:
        setup_session.close()

    callback = BillerResponse(
        status=BillerStatus.SUCCESS,
        message="TopUpNet payment completed",
        transaction_id="TOP-HC6-CONCURRENT",
        paylink_reference="PL-HC6-CONCURRENT",
    )
    start = Barrier(2)
    applied_count = 0
    applied_lock = Lock()

    def deliver_callback() -> bool:
        nonlocal applied_count
        db = pg_session_factory()
        try:
            start.wait(timeout=5)

            def apply_success(response: BillerResponse) -> None:
                nonlocal applied_count
                with applied_lock:
                    applied_count += 1
                LedgerService(db).charge(
                    hold_id,
                    actor_id="topupnet-callback",
                    reason="Concurrent TopUpNet confirmation",
                )

            return process_topupnet_callback_once(db, callback, apply_success)
        finally:
            db.close()

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(lambda _: deliver_callback(), range(2)))

    assert sorted(results) == [False, True]
    assert applied_count == 1

    check = pg_session_factory()
    try:
        ledger = LedgerService(check)
        assert ledger.balance(wallet_id).available == Decimal("100.00")
        assert ledger.balance(wallet_id).held == Decimal("0.00")
        assert (
            check.scalar(
                select(func.count()).select_from(LedgerEntry).where(
                    LedgerEntry.payment_id == payment_id,
                    LedgerEntry.entry_type == CHARGE,
                )
            )
            == 1
        )
        receipt = check.scalar(
            select(TopUpNetCallbackReceipt).where(
                TopUpNetCallbackReceipt.paylink_reference == "PL-HC6-CONCURRENT"
            )
        )
        assert receipt is not None
        assert receipt.duplicate_count == 1
    finally:
        check.close()
