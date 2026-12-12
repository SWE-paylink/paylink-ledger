"""FR-25 / NFR-5: every money movement and every admin action leaves an audit record
with who, why and when. One test walks through all the flows Person 1 owns."""
import uuid

from sqlalchemy import select

from app.audit.models import AuditLog
from app.audit.service import AuditService
from app.ledger.service import LedgerService

ADMIN = {"actor_id": "admin-1"}


def _walk_through_every_flow(client, session):
    # accounts + agents
    account = client.post(
        "/api/accounts/register", json={"name": "Youssef", "phone_number": "01012345678"}
    ).json()
    account_id, wallet_id = account["account_id"], uuid.UUID(account["wallet_id"])
    for action in ("verify", "block", "unblock"):
        client.post(f"/api/accounts/{account_id}/{action}", json={**ADMIN, "reason": "test"})
    client.post("/api/agents", json={"name": "Shop", "contact_number": "01099998888", **ADMIN})

    # ledger: top-up, failed top-up, hold + charge, hold + release
    ledger = LedgerService(session)
    ledger.top_up(wallet_id, "500", "CARD", card_token="tok_visa")
    ledger.top_up(wallet_id, "10", "CARD", card_token="tok_expired")
    paid = uuid.uuid4()
    ledger.charge(ledger.hold(wallet_id, "100", paid, actor_id="payments").hold_id, actor_id="payments")
    ledger.release(ledger.hold(wallet_id, "50", uuid.uuid4(), actor_id="payments").hold_id, actor_id="payments")

    # refund requests: approve one, reject one
    url = f"/api/payments/{paid}/refund-requests"
    first = client.post(url, json={"amount": "40", "reason": "x", "requested_by": "c"}).json()
    client.post(f"/api/refund-requests/{first['refund_id']}/approve", json={"decided_by": "support-1"})
    second = client.post(url, json={"amount": "20", "reason": "x", "requested_by": "c"}).json()
    client.post(
        f"/api/refund-requests/{second['refund_id']}/reject",
        json={"decided_by": "support-1", "reason": "Delivered"},
    )

    # biller catalog
    biller = client.post("/api/admin/billers", json={"name": "NewCo", **ADMIN}).json()["biller_id"]
    client.put(f"/api/admin/billers/{biller}", json={"name": "NewCo EG", **ADMIN})
    service = client.post(
        "/api/admin/services",
        json={"biller_id": biller, "name": "Bill", "min_amount": "5", "max_amount": "100", **ADMIN},
    ).json()["service_id"]
    client.put(f"/api/admin/services/{service}", json={"max_amount": "200", **ADMIN})
    client.patch(f"/api/admin/services/{service}/disable", json={**ADMIN, "reason": "Retired"})
    client.patch(f"/api/admin/billers/{biller}/disable", json={**ADMIN, "reason": "Contract ended"})


def test_every_flow_writes_its_audit_record(client, session):
    _walk_through_every_flow(client, session)
    actions = set(session.scalars(select(AuditLog.action)))
    assert actions >= {
        "account.register", "account.verify", "account.block", "account.unblock", "agent.create",
        "ledger.top_up", "ledger.top_up_failed", "ledger.hold", "ledger.charge",
        "ledger.hold_release", "ledger.refund",
        "refund.requested", "refund.approved", "refund.rejected",
        "biller.create", "biller.update", "biller.disable",
        "service.create", "service.update", "service.disable",
    }


def test_every_audit_record_says_who_why_and_when(client, session):
    _walk_through_every_flow(client, session)
    records = list(session.scalars(select(AuditLog)))
    assert records
    for record in records:
        assert record.actor_id.strip(), record.action
        assert record.reason and record.reason.strip(), record.action
        assert record.created_at is not None, record.action


def test_every_ledger_entry_is_audited_and_linked(client, session):
    """NFR-5: the automated ledger-vs-audit check must give 100%."""
    _walk_through_every_flow(client, session)
    coverage = AuditService(session).ledger_coverage()
    assert coverage.total_entries > 0
    assert coverage.percentage == 100 and coverage.missing_entry_ids == []
