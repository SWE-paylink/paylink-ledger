import uuid
from decimal import Decimal

from app.accounts.service import AccountService
from app.ledger.service import LedgerService
from app.payments.service import PaymentService
from app.payments.states import PaymentState


def _unknown_payment(session, reference):
    account = AccountService(session).register(reference, f"010{uuid.uuid4().int % 10**8:08d}")
    LedgerService(session).top_up(account.wallet.wallet_id, "150.00", "CARD", card_token="tok_visa")
    payment = PaymentService(session).create_payment(
        reference=reference,
        idempotency_key=str(uuid.uuid4()),
        wallet_id=account.wallet.wallet_id,
        service_id=uuid.uuid4(),
        bill_amount=Decimal("100.00"),
        fee_amount=Decimal("2.50"),
    )
    service = PaymentService(session)
    service.hold_payment(payment.payment_id)
    service.transition_payment(payment.payment_id, PaymentState.SENT_TO_BILLER)
    service.transition_payment(payment.payment_id, PaymentState.UNKNOWN, "waiting")
    return payment, account.wallet.wallet_id


def test_topupnet_success_callback_is_idempotent(client, session):
    payment, wallet_id = _unknown_payment(session, "TOP-API-001")
    callback = {
        "status": "success",
        "message": "TopUpNet completed",
        "transaction_id": "TOP-1",
        "paylink_reference": payment.reference,
    }

    first = client.post("/api/payments/topupnet/callback", json=callback)
    second = client.post("/api/payments/topupnet/callback", json=callback)

    assert first.status_code == 200
    assert first.json()["processed"] is True
    assert second.status_code == 200
    assert second.json()["processed"] is False
    assert PaymentState(first.json()["payment"]["status"]) is PaymentState.COMPLETED
    assert LedgerService(session).balance(wallet_id).held == Decimal("0.00")


def test_topupnet_failure_callback_releases_hold(client, session):
    payment, wallet_id = _unknown_payment(session, "TOP-API-002")
    response = client.post(
        "/api/payments/topupnet/callback",
        json={
            "status": "failed",
            "message": "TopUpNet rejected",
            "transaction_id": "TOP-2",
            "paylink_reference": payment.reference,
        },
    )

    assert response.status_code == 200
    assert response.json()["payment"]["status"] == PaymentState.FAILED.value
    assert LedgerService(session).balance(wallet_id).available == Decimal("150.00")
