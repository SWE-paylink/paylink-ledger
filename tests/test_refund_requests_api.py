import uuid


def _charged_payment(client, session):
    """Register, top up 500, hold + charge 100 -> (wallet_id, payment_id)."""
    from app.ledger.service import LedgerService

    account = client.post(
        "/api/accounts/register", json={"name": "Youssef", "phone_number": "01012345678"}
    ).json()
    wallet_id = uuid.UUID(account["wallet_id"])
    ledger = LedgerService(session)
    ledger.top_up(wallet_id, "500.00", "CARD", card_token="tok_visa")
    payment = uuid.uuid4()
    hold = ledger.hold(wallet_id, "100", payment, actor_id="payments")
    ledger.charge(hold.hold_id, actor_id="payments")
    return wallet_id, payment


def test_request_then_approve_through_the_api(client, session):
    wallet_id, payment = _charged_payment(client, session)

    created = client.post(
        f"/api/payments/{payment}/refund-requests",
        json={"amount": "40.00", "reason": "Wrong biller", "requested_by": "customer-1"},
    )
    assert created.status_code == 201
    refund_id = created.json()["refund_id"]
    assert created.json()["status"] == "PENDING"

    pending = client.get("/api/refund-requests", params={"status": "PENDING"}).json()
    assert [r["refund_id"] for r in pending] == [refund_id]

    approved = client.post(f"/api/refund-requests/{refund_id}/approve", json={"decided_by": "support-1"})
    assert approved.status_code == 200 and approved.json()["status"] == "APPROVED"
    assert client.get(f"/api/wallets/{wallet_id}/balance").json()["available"] == "440.00"


def test_reject_through_the_api(client, session):
    wallet_id, payment = _charged_payment(client, session)
    refund_id = client.post(
        f"/api/payments/{payment}/refund-requests",
        json={"amount": "40", "reason": "x", "requested_by": "c"},
    ).json()["refund_id"]
    rejected = client.post(
        f"/api/refund-requests/{refund_id}/reject",
        json={"decided_by": "support-1", "reason": "Service was delivered"},
    )
    assert rejected.status_code == 200 and rejected.json()["status"] == "REJECTED"
    assert client.get(f"/api/wallets/{wallet_id}/balance").json()["available"] == "400.00"


def test_error_codes(client, session):
    _, payment = _charged_payment(client, session)
    url = f"/api/payments/{payment}/refund-requests"
    ok = {"amount": "40", "reason": "x", "requested_by": "c"}

    assert client.post(f"/api/payments/{uuid.uuid4()}/refund-requests", json=ok).status_code == 404
    assert client.post(url, json={**ok, "amount": "0"}).status_code == 422
    assert client.post(url, json={**ok, "amount": "500"}).status_code == 409  # more than charged
    assert client.post(f"/api/refund-requests/{uuid.uuid4()}/approve", json={"decided_by": "s"}).status_code == 404

    refund_id = client.post(url, json=ok).json()["refund_id"]
    client.post(f"/api/refund-requests/{refund_id}/reject", json={"decided_by": "s", "reason": "no"})
    assert client.post(f"/api/refund-requests/{refund_id}/approve", json={"decided_by": "s"}).status_code == 409
