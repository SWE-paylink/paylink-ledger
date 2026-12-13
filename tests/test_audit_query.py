import uuid
from datetime import datetime, timedelta, timezone

import pytest

from app.audit.service import AuditService
from app.ledger.models import AVAILABLE, TOP_UP, LedgerEntry
from app.ledger.service import LedgerService


def _seed(session):
    """3 audit records: two for biller-1 by admin-1/admin-2, one financial ledger record."""
    audit = AuditService(session)
    audit.log(actor_id="admin-1", action="biller.create", entity="biller", entity_id="b1", reason="r")
    audit.log(actor_id="admin-2", action="biller.disable", entity="biller", entity_id="b1", reason="r")
    audit.log(actor_id="admin-1", action="service.create", entity="biller_service", entity_id="s1", reason="r")
    return audit


def test_search_without_filters_returns_everything_newest_first(session):
    audit = _seed(session)
    page = audit.search()
    assert page.total == 3
    assert [r.action for r in page.items] == ["service.create", "biller.disable", "biller.create"]


def test_search_filters_combine(session):
    audit = _seed(session)
    assert audit.search(entity="biller").total == 2
    assert audit.search(entity="biller", entity_id="b1", actor_id="admin-2").total == 1
    assert audit.search(action="service.create").items[0].entity_id == "s1"
    assert audit.search(actor_id="nobody").total == 0


def test_search_by_date_range(session):
    audit = _seed(session)
    now = datetime.now(timezone.utc)
    assert audit.search(date_from=now - timedelta(hours=1)).total == 3
    assert audit.search(date_from=now + timedelta(hours=1)).total == 0
    assert audit.search(date_to=now - timedelta(hours=1)).total == 0


def test_search_paginates_and_reports_the_total(session):
    audit = _seed(session)
    first = audit.search(limit=2, offset=0)
    second = audit.search(limit=2, offset=2)
    assert (first.total, len(first.items), len(second.items)) == (3, 2, 1)
    assert {r.id for r in first.items}.isdisjoint({r.id for r in second.items})


def test_search_by_payment_follows_the_ledger_link(session):
    from app.accounts.service import AccountService

    wallet_id = AccountService(session).register("Pay", "01000000001").wallet.wallet_id
    ledger = LedgerService(session)
    ledger.top_up(wallet_id, "500", "CARD", card_token="tok_visa")
    payment = uuid.uuid4()
    hold = ledger.hold(wallet_id, "100", payment, actor_id="payments")
    ledger.charge(hold.hold_id, actor_id="payments")
    ledger.hold(wallet_id, "50", uuid.uuid4(), actor_id="payments")  # another payment

    page = AuditService(session).search(payment_id=payment)
    assert {r.action for r in page.items} == {"ledger.hold", "ledger.charge"}
    assert all(r.ledger_entry_id is not None for r in page.items)


def test_get_returns_one_record_or_none(session):
    audit = _seed(session)
    record = audit.search().items[0]
    assert audit.get(record.id).action == record.action
    assert audit.get(99999) is None


def test_ledger_coverage_is_100_percent_when_every_entry_is_audited(session):
    from app.accounts.service import AccountService

    wallet_id = AccountService(session).register("Cov", "01000000002").wallet.wallet_id
    LedgerService(session).top_up(wallet_id, "100", "CARD", card_token="tok_visa")
    coverage = AuditService(session).ledger_coverage()
    assert coverage.total_entries == coverage.audited_entries == 1
    assert coverage.percentage == 100 and coverage.missing_entry_ids == []


def test_ledger_coverage_finds_an_entry_without_audit(session):
    from app.accounts.service import AccountService

    wallet_id = AccountService(session).register("Cov", "01000000003").wallet.wallet_id
    sneaky = LedgerEntry(
        wallet_id=wallet_id, balance_type=AVAILABLE, entry_type=TOP_UP, amount="5.00",
        description="written without an audit record",
    )
    session.add(sneaky)
    session.commit()

    coverage = AuditService(session).ledger_coverage()
    assert coverage.percentage == 0
    assert coverage.missing_entry_ids == [sneaky.entry_id]


# ----------------------------------------------------------------------------- API
def test_api_lists_and_filters_audit_logs(client, session):
    _seed(session)
    body = client.get("/api/audit-logs", params={"entity": "biller", "limit": 1}).json()
    assert body["total"] == 2 and body["limit"] == 1 and body["offset"] == 0
    assert len(body["items"]) == 1
    item = body["items"][0]
    assert item["action"] == "biller.disable" and item["metadata"] is None
    assert {"id", "actor_id", "entity_id", "reason", "created_at", "ledger_entry_id"} <= item.keys()


def test_api_get_one_and_404(client, session):
    _seed(session)
    first = client.get("/api/audit-logs").json()["items"][0]
    assert client.get(f"/api/audit-logs/{first['id']}").json()["id"] == first["id"]
    assert client.get("/api/audit-logs/99999").status_code == 404


@pytest.mark.parametrize(
    "params",
    [{"limit": 0}, {"limit": 1000}, {"offset": -1}, {"payment_id": "not-a-uuid"},
     {"date_from": "2026-12-02T00:00:00Z", "date_to": "2026-12-01T00:00:00Z"}],
)
def test_api_rejects_bad_query_parameters(client, params):
    assert client.get("/api/audit-logs", params=params).status_code == 422


def test_api_ledger_coverage(client, session):
    from app.accounts.service import AccountService

    wallet_id = AccountService(session).register("Cov", "01000000004").wallet.wallet_id
    LedgerService(session).top_up(wallet_id, "100", "CARD", card_token="tok_visa")
    body = client.get("/api/audit-logs/ledger-coverage").json()
    assert body == {
        "total_entries": 1, "audited_entries": 1, "percentage": "100.00", "missing_entry_ids": [],
    }
