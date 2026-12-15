"""API tests proving fee and limit settings can be changed at runtime."""

from decimal import Decimal

from app.catalog.models import Biller, BillerService
from app.fees.service import DatabaseFeeCalculator


def test_admin_can_create_and_update_fee_without_restarting_app(client, session) -> None:
    biller = Biller(name="Admin Fee Biller")
    service = BillerService(
        biller=biller,
        name="Electricity Bill",
        min_amount=Decimal("5.00"),
        max_amount=Decimal("10000.00"),
    )
    session.add(biller)
    session.flush()

    create_response = client.post(
        "/api/admin/fees/rules",
        json={
            "service_id": str(service.service_id),
            "calculation_type": "FIXED",
            "fixed_amount": "2.50",
            "actor_id": "admin-1",
            "reason": "Initial fee",
        },
    )
    assert create_response.status_code == 201, create_response.text
    rule_id = create_response.json()["fee_rule_id"]

    calculator = DatabaseFeeCalculator(session)
    assert calculator.calculate(service.service_id, Decimal("100.00")) == Decimal("2.50")

    update_response = client.put(
        f"/api/admin/fees/rules/{rule_id}",
        json={
            "service_id": str(service.service_id),
            "calculation_type": "FIXED",
            "fixed_amount": "3.25",
            "actor_id": "admin-1",
            "reason": "Change fee at runtime",
        },
    )
    assert update_response.status_code == 200, update_response.text
    assert calculator.calculate(service.service_id, Decimal("100.00")) == Decimal("3.25")


def test_admin_can_create_a_limit_policy(client) -> None:
    response = client.post(
        "/api/admin/limits/policies",
        json={
            "min_payment": "5.00",
            "max_payment": "10000.00",
            "basic_daily_limit": "5000.00",
            "verified_daily_limit": "30000.00",
            "actor_id": "admin-1",
            "reason": "Set payment limits",
        },
    )
    assert response.status_code == 201, response.text
    assert response.json()["basic_daily_limit"] == "5000.00"
    assert response.json()["verified_daily_limit"] == "30000.00"
