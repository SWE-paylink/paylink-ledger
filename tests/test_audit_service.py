
import pytest
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from app.audit.models import AuditLog, ImmutableAuditError
from app.audit.service import AuditService
from app.database import Base
from app.ledger.models import AVAILABLE, TOP_UP, LedgerEntry


def test_log_creates_audit_record():
    # Arrange
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()
    service = AuditService(session)

    # Act
    record = service.log(
        actor_id="System",
        action="wallet.top_up",
        entity="wallet",
        entity_id="42",
        reason="Simulated card top-up",
    )

    # Assert
    assert record.id is not None
    assert record.actor_id == "System"
    assert record.action == "wallet.top_up"
    assert record.entity == "wallet"
    assert record.entity_id == "42"
    assert record.reason == "Simulated card top-up"
    assert record.created_at is not None


def _session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine)()


def _ledger_entry(session) -> LedgerEntry:
    from app.accounts.service import AccountService

    wallet_id = AccountService(session).register("Audit", "01000000009").wallet.wallet_id
    entry = LedgerEntry(
        wallet_id=wallet_id, balance_type=AVAILABLE, entry_type=TOP_UP, amount="10.00",
        description="Card top-up",
    )
    session.add(entry)
    session.flush()
    return entry


def test_log_can_link_a_financial_record_to_its_ledger_entry():
    session = _session()
    entry = _ledger_entry(session)
    record = AuditService(session).log(
        actor_id="System", action="ledger.top_up", entity="ledger_entry",
        entity_id=str(entry.entry_id), reason="Card top-up", ledger_entry_id=entry.entry_id,
    )
    assert record.ledger_entry_id == entry.entry_id


def test_admin_audit_has_no_ledger_entry():
    record = AuditService(_session()).log(
        actor_id="admin-1", action="biller.disable", entity="biller", entity_id="x", reason="r"
    )
    assert record.ledger_entry_id is None


def test_a_ledger_entry_has_at_most_one_audit_record():
    session = _session()
    entry = _ledger_entry(session)
    audit = AuditService(session)
    kwargs = dict(
        actor_id="System", action="ledger.top_up", entity="ledger_entry",
        entity_id=str(entry.entry_id), reason="r", ledger_entry_id=entry.entry_id,
    )
    audit.log(**kwargs)
    with pytest.raises(IntegrityError):
        audit.log(**kwargs)


def test_audit_records_cannot_be_changed_or_deleted():
    session = _session()
    audit = AuditService(session)
    record = audit.log(actor_id="a", action="x.y", entity="e", entity_id="1", reason="r")

    record.reason = "tampered"
    with pytest.raises(ImmutableAuditError):
        session.flush()
    session.rollback()

    record = session.get(AuditLog, record.id)
    session.delete(record)
    with pytest.raises(ImmutableAuditError):
        session.flush()
    session.rollback()
