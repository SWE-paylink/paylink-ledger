import uuid
from decimal import Decimal

import pytest
from sqlalchemy import select

from app.accounts.service import AccountService
from app.audit.models import AuditLog
from app.ledger.models import LedgerEntry, RefundRequest
from app.ledger.refunds import (
    InvalidRefundRequestStateError,
    RefundRequestNotFoundError,
    RefundRequestService,
)
from app.ledger.service import LedgerService, RefundError

D = Decimal


@pytest.fixture
def ledger(session):
    return LedgerService(session)


@pytest.fixture
def refunds(session):
    return RefundRequestService(session)


@pytest.fixture
def charged(session, ledger):
    """A wallet with 500.00 where a 100.00 payment was held and charged -> (wallet_id, payment_id)."""
    account = AccountService(session).register("Youssef", "01012345678")
    wallet_id = account.wallet.wallet_id
    ledger.top_up(wallet_id, "500.00", "CARD", card_token="tok_visa")
    payment = uuid.uuid4()
    hold = ledger.hold(wallet_id, "100", payment, actor_id="payments")
    ledger.charge(hold.hold_id, actor_id="payments")
    return wallet_id, payment


def test_request_is_pending_and_moves_no_money(ledger, refunds, charged):
    wallet_id, payment = charged
    req = refunds.request(payment, "40", reason="Wrong biller", requested_by="customer-1")
    assert req.status == "PENDING"
    assert req.amount == D("40.00")
    assert ledger.balance(wallet_id).available == D("400.00")  # unchanged until approval


def test_approve_posts_the_refund_and_marks_the_request(ledger, refunds, charged):
    wallet_id, payment = charged
    req = refunds.request(payment, "40", reason="Wrong biller", requested_by="customer-1")
    done = refunds.approve(req.refund_id, decided_by="support-1")
    assert done.status == "APPROVED"
    assert done.decided_by == "support-1"
    assert ledger.balance(wallet_id).available == D("440.00")


def test_approving_twice_does_not_refund_twice(ledger, refunds, charged):
    wallet_id, payment = charged
    req = refunds.request(payment, "40", reason="x", requested_by="c")
    refunds.approve(req.refund_id, decided_by="support-1")
    refunds.approve(req.refund_id, decided_by="support-1")  # duplicate click: no-op
    assert ledger.balance(wallet_id).available == D("440.00")


def test_reject_changes_no_balance_and_keeps_the_reason(ledger, refunds, charged):
    wallet_id, payment = charged
    req = refunds.request(payment, "40", reason="x", requested_by="c")
    done = refunds.reject(req.refund_id, decided_by="support-1", reason="Service was delivered")
    assert done.status == "REJECTED"
    assert done.decision_reason == "Service was delivered"
    assert ledger.balance(wallet_id).available == D("400.00")


def test_a_decided_request_cannot_change_its_decision(refunds, charged):
    _, payment = charged
    req = refunds.request(payment, "40", reason="x", requested_by="c")
    refunds.reject(req.refund_id, decided_by="s", reason="no")
    with pytest.raises(InvalidRefundRequestStateError):
        refunds.approve(req.refund_id, decided_by="s")
    other = refunds.request(payment, "10", reason="y", requested_by="c")
    refunds.approve(other.refund_id, decided_by="s")
    with pytest.raises(InvalidRefundRequestStateError):
        refunds.reject(other.refund_id, decided_by="s", reason="late")


def test_only_charged_payments_can_be_requested(session, ledger, refunds):
    account = AccountService(session).register("Sara", "01098765432")
    ledger.top_up(account.wallet.wallet_id, "500", "CARD", card_token="tok_visa")
    payment = uuid.uuid4()
    ledger.hold(account.wallet.wallet_id, "100", payment, actor_id="payments")  # ACTIVE, not charged
    with pytest.raises(RefundError):
        refunds.request(payment, "10", reason="x", requested_by="c")


def test_pending_requests_count_against_the_charged_amount(refunds, charged):
    _, payment = charged
    refunds.request(payment, "70", reason="a", requested_by="c")
    with pytest.raises(RefundError):  # 70 pending + 40 > 100 charged
        refunds.request(payment, "40", reason="b", requested_by="c")
    refunds.request(payment, "30", reason="c", requested_by="c")  # exactly the rest is fine


def test_unknown_request(refunds):
    with pytest.raises(RefundRequestNotFoundError):
        refunds.approve(uuid.uuid4(), decided_by="s")


def test_list_filters_by_status(refunds, charged):
    _, payment = charged
    a = refunds.request(payment, "10", reason="a", requested_by="c")
    b = refunds.request(payment, "20", reason="b", requested_by="c")
    refunds.reject(b.refund_id, decided_by="s", reason="no")
    assert [r.refund_id for r in refunds.list(status="PENDING")] == [a.refund_id]
    assert len(refunds.list()) == 2


def test_every_step_is_audited(session, refunds, charged):
    _, payment = charged
    req = refunds.request(payment, "40", reason="x", requested_by="customer-1")
    refunds.approve(req.refund_id, decided_by="support-1")
    actions = set(session.scalars(select(AuditLog.action)))
    assert {"refund.requested", "refund.approved", "ledger.refund"} <= actions


def test_approval_and_ledger_entry_are_one_transaction(session, refunds, charged):
    _, payment = charged
    req = refunds.request(payment, "40", reason="x", requested_by="c")
    refunds.approve(req.refund_id, decided_by="s")
    entries = list(session.scalars(select(LedgerEntry).where(LedgerEntry.entry_type == "REFUND")))
    assert len(entries) == 1 and entries[0].amount == D("40.00")
    assert session.get(RefundRequest, req.refund_id).status == "APPROVED"
