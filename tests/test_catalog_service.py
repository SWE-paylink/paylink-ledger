import uuid
from decimal import Decimal

import pytest
from sqlalchemy import select

from app.audit.models import AuditLog
from app.catalog.service import (
    AmountOutOfRangeError,
    BillerNotFoundError,
    CatalogService,
    DuplicateNameError,
    InvalidAmountRangeError,
    InvalidStateError,
    ServiceNotFoundError,
)

METER = {"field_name": "meter_number", "field_type": "NUMBER", "is_required": True}


def _actions(session):
    return [a.action for a in session.scalars(select(AuditLog).order_by(AuditLog.id))]


def _biller_with_service(session, name="ElectroCo", min_amount="5", max_amount="10000"):
    catalog = CatalogService(session)
    biller = catalog.create_biller(name, actor_id="admin-1")
    service = catalog.create_service(
        biller.biller_id, "Electricity Bill", min_amount, max_amount, [METER], actor_id="admin-1"
    )
    return catalog, biller, service


# ------------------------------------------------------------------ billers (FR-6)
def test_create_biller_is_active_and_audited(session):
    biller = CatalogService(session).create_biller("ElectroCo", actor_id="admin-1")
    assert biller.status == "ACTIVE"
    assert _actions(session) == ["biller.create"]


def test_create_biller_rejects_duplicate_name_and_writes_nothing(session):
    catalog = CatalogService(session)
    catalog.create_biller("ElectroCo", actor_id="admin-1")
    with pytest.raises(DuplicateNameError):
        catalog.create_biller("ElectroCo", actor_id="admin-1")
    assert _actions(session) == ["biller.create"]


def test_update_biller_renames_and_audits(session):
    catalog = CatalogService(session)
    biller = catalog.create_biller("Electro", actor_id="admin-1")
    updated = catalog.update_biller(biller.biller_id, name="ElectroCo", actor_id="admin-1")
    assert updated.name == "ElectroCo"
    assert _actions(session) == ["biller.create", "biller.update"]


def test_disable_biller_then_disabling_again_is_a_conflict(session):
    catalog = CatalogService(session)
    biller = catalog.create_biller("ElectroCo", actor_id="admin-1")
    catalog.disable_biller(biller.biller_id, actor_id="admin-1", reason="Contract ended")
    assert biller.status == "DISABLED"
    with pytest.raises(InvalidStateError):
        catalog.disable_biller(biller.biller_id, actor_id="admin-1", reason="again")
    assert _actions(session) == ["biller.create", "biller.disable"]


def test_unknown_biller_raises_not_found(session):
    with pytest.raises(BillerNotFoundError):
        CatalogService(session).disable_biller(uuid.uuid4(), actor_id="a", reason="x")


# ----------------------------------------------------------------- services (FR-6)
def test_create_service_stores_decimal_limits_and_fields(session):
    _, _, service = _biller_with_service(session)
    assert service.min_amount == Decimal("5.00") and service.max_amount == Decimal("10000.00")
    assert [f.field_name for f in service.fields] == ["meter_number"]
    assert "service.create" in _actions(session)


def test_create_service_rejects_min_greater_than_max(session):
    catalog = CatalogService(session)
    biller = catalog.create_biller("ElectroCo", actor_id="admin-1")
    with pytest.raises(InvalidAmountRangeError):
        catalog.create_service(biller.biller_id, "Bill", "500", "100", [METER], actor_id="a")


@pytest.mark.parametrize("low,high", [("1", "100"), ("5", "10000.01"), ("0", "50")])
def test_create_service_rejects_limits_outside_the_system_range(session, low, high):
    catalog = CatalogService(session)
    biller = catalog.create_biller("ElectroCo", actor_id="admin-1")
    with pytest.raises(InvalidAmountRangeError):  # system range is 5 - 10,000 EGP
        catalog.create_service(biller.biller_id, "Bill", low, high, [METER], actor_id="a")


def test_create_service_rejects_duplicate_name_inside_the_same_biller(session):
    catalog, biller, _ = _biller_with_service(session)
    with pytest.raises(DuplicateNameError):
        catalog.create_service(biller.biller_id, "Electricity Bill", "5", "100", [METER], actor_id="a")


def test_create_service_on_unknown_biller(session):
    with pytest.raises(BillerNotFoundError):
        CatalogService(session).create_service(uuid.uuid4(), "Bill", "5", "100", [], actor_id="a")


def test_update_service_changes_limits_and_audits(session):
    catalog, _, service = _biller_with_service(session)
    catalog.update_service(service.service_id, max_amount="5000", actor_id="admin-1")
    assert service.max_amount == Decimal("5000.00")
    assert _actions(session)[-1] == "service.update"


def test_update_service_validates_the_resulting_range(session):
    catalog, _, service = _biller_with_service(session)
    with pytest.raises(InvalidAmountRangeError):
        catalog.update_service(service.service_id, min_amount="20000", actor_id="a")


def test_disable_service(session):
    catalog, _, service = _biller_with_service(session)
    catalog.disable_service(service.service_id, actor_id="admin-1", reason="Retired")
    assert service.status == "DISABLED"
    with pytest.raises(ServiceNotFoundError):
        catalog.disable_service(uuid.uuid4(), actor_id="a", reason="x")


# ---------------------------------------------------------- customer reads (FR-7)
def test_customers_only_see_active_billers_services_and_fields(session):
    catalog, biller, service = _biller_with_service(session)
    other = catalog.create_biller("AquaCo", actor_id="admin-1")
    catalog.disable_biller(other.biller_id, actor_id="admin-1", reason="x")

    assert [b.name for b in catalog.list_billers()] == ["ElectroCo"]
    assert [s.name for s in catalog.list_services(biller.biller_id)] == ["Electricity Bill"]
    assert [f.field_name for f in catalog.get_fields(service.service_id)] == ["meter_number"]

    with pytest.raises(BillerNotFoundError):  # disabled biller is hidden from customers
        catalog.list_services(other.biller_id)


def test_disabled_service_is_hidden_from_customers(session):
    catalog, biller, service = _biller_with_service(session)
    catalog.disable_service(service.service_id, actor_id="a", reason="x")
    assert catalog.list_services(biller.biller_id) == []
    with pytest.raises(ServiceNotFoundError):
        catalog.get_fields(service.service_id)


def test_disabling_a_biller_hides_its_services_and_fields(session):
    catalog, biller, service = _biller_with_service(session)
    catalog.disable_biller(biller.biller_id, actor_id="a", reason="x")
    with pytest.raises(ServiceNotFoundError):
        catalog.get_fields(service.service_id)


# ------------------------------------------- used by Payment Processing (Person 2)
def test_validate_amount_accepts_the_limits_and_rejects_outside(session):
    catalog, _, service = _biller_with_service(session, min_amount="10", max_amount="500")
    catalog.validate_amount(service.service_id, "10.00")
    catalog.validate_amount(service.service_id, Decimal("500"))
    for bad in ("9.99", "500.01"):
        with pytest.raises(AmountOutOfRangeError):
            catalog.validate_amount(service.service_id, bad)


def test_validate_amount_rejects_a_disabled_service(session):
    catalog, _, service = _biller_with_service(session)
    catalog.disable_service(service.service_id, actor_id="a", reason="x")
    with pytest.raises(ServiceNotFoundError):
        catalog.validate_amount(service.service_id, "100")
