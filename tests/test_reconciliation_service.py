import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import select

from app.accounts.service import AccountService
from app.catalog.service import CatalogService
from app.ledger.service import LedgerService
from app.payments.models import Payment
from app.payments.service import PaymentService
from app.payments.states import PaymentState
from app.reconciliation.models import ReconciliationItemRecord, ReconciliationReport
from app.reconciliation.service import ReconciliationService
from app.reconciliation.worker import handle_request


def _pending_payment(session):
    account = AccountService(session).register("Recon User", f"010{uuid.uuid4().int % 10**8:08d}")
    LedgerService(session).top_up(account.wallet.wallet_id, "150.00", "CARD", card_token="tok_visa")
    biller = CatalogService(session).create_biller("ReconCo", "test")
    service = CatalogService(session).create_service(
        biller.biller_id, "Electricity", "5.00", "1000.00", [], "test"
    )
    payment = PaymentService(session).create_payment(
        reference="RECON-001",
        idempotency_key=str(uuid.uuid4()),
        wallet_id=account.wallet.wallet_id,
        service_id=service.service_id,
        bill_amount=Decimal("100.00"),
        fee_amount=Decimal("2.50"),
    )
    payments = PaymentService(session)
    payments.hold_payment(payment.payment_id)
    payments.transition_payment(payment.payment_id, PaymentState.SENT_TO_BILLER)
    payments.transition_payment(payment.payment_id, PaymentState.UNKNOWN, "waiting")
    return payment, account.wallet.wallet_id


def test_reconciliation_persists_report_and_applies_success(session):
    payment, wallet_id = _pending_payment(session)
    report = ReconciliationService(session).run(
        "ReconCo",
        date.today(),
        "paylink_reference,biller_transaction_id,service_id,amount,currency,status,settled_at\n"
        f"{payment.reference},RC-1,Electricity,100.00,EGP,SETTLED,2026-12-18T12:00:00Z\n",
        apply=True,
    )

    saved_payment = session.scalar(select(Payment).where(Payment.payment_id == payment.payment_id))
    saved_item = session.scalar(
        select(ReconciliationItemRecord).where(
            ReconciliationItemRecord.report_id == report.report_id
        )
    )
    assert saved_payment.status == PaymentState.COMPLETED.value
    assert saved_item.applied is True
    assert report.applied_count == 1
    assert LedgerService(session).balance(wallet_id).held == Decimal("0.00")


def test_reconciliation_can_be_run_asynchronously(session):
    payment, _ = _pending_payment(session)

    class Response:
        text = (
            "paylink_reference,biller_transaction_id,service_id,amount,currency,status,settled_at\n"
            f"{payment.reference},RC-2,Electricity,100.00,EGP,SETTLED,2026-12-18T12:00:00Z\n"
        )

        def raise_for_status(self):
            pass

    handle_request(
        '{"biller_name":"ReconCo","file_day":"2026-12-18",'
        '"settlement_url":"http://recon.test/settlement","apply":false}',
        session_factory=lambda: session,
        http_get=lambda url, timeout: Response(),
    )

    assert session.query(ReconciliationReport).count() == 1


def test_reconciliation_run_endpoint_returns_persisted_items(client, session):
    payment, _ = _pending_payment(session)
    response = client.post(
        "/api/reconciliation/run",
        json={
            "biller_name": "ReconCo",
            "file_day": date.today().isoformat(),
            "settlement_csv": (
                "paylink_reference,amount,status\n"
                f"{payment.reference},100.00,SETTLED\n"
            ),
            "apply": False,
        },
    )

    assert response.status_code == 200
    assert response.json()["biller_name"] == "ReconCo"
    assert response.json()["items"][0]["kind"] == "resolve_completed"
