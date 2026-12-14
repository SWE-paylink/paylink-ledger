"""Fast Flask tests for the local mock billers; no real network calls are made."""

from datetime import datetime, timezone

from mock_billers import aquaco_mock, electroco_mock, topupnet_mock


def _utc_today() -> str:
    return datetime.now(timezone.utc).date().isoformat()


def test_electroco_mock_records_payments_and_returns_settlement_csv() -> None:
    electroco_mock.SETTLEMENT_RECORDS.clear()
    client = electroco_mock.app.test_client()

    success = client.post(
        "/pay",
        json={
            "paylink_reference": "PL-ECO-001",
            "service_id": "ELECTRICITY",
            "amount_piasters": 35000,
        },
    )
    assert success.status_code == 200
    assert success.json["status"] == "success"
    assert success.json["paylink_reference"] == "PL-ECO-001"

    rejected = client.post(
        "/pay",
        json={
            "paylink_reference": "PL-ECO-002",
            "service_id": "ELECTRICITY",
            "amount_piasters": 12500,
            "mock_scenario": "reject",
        },
    )
    assert rejected.status_code == 200
    assert rejected.json["status"] == "rejected"

    failure = client.post(
        "/pay",
        json={
            "paylink_reference": "PL-ECO-003",
            "amount_piasters": 10000,
            "mock_failure": True,
        },
    )
    assert failure.status_code == 500

    settlement = client.get(f"/settlement?date={_utc_today()}")
    assert settlement.status_code == 200
    assert settlement.mimetype == "text/csv"
    assert "PL-ECO-001" in settlement.get_data(as_text=True)
    assert "PL-ECO-002" in settlement.get_data(as_text=True)
    assert "350.00" in settlement.get_data(as_text=True)
    assert "PL-ECO-003" not in settlement.get_data(as_text=True)


def test_aquaco_mock_records_payments_and_returns_settlement_csv() -> None:
    aquaco_mock.SETTLEMENT_RECORDS.clear()
    client = aquaco_mock.app.test_client()

    success = client.post(
        "/pay",
        data=(
            "<pay><paylink_reference>PL-AQUA-001</paylink_reference>"
            "<service_id>WATER</service_id><amount>125.00</amount></pay>"
        ),
    )
    assert success.status_code == 200
    assert b"<code>0</code>" in success.data
    assert b"<paylink_reference>PL-AQUA-001</paylink_reference>" in success.data

    rejected = client.post(
        "/pay",
        data=(
            "<pay><paylink_reference>PL-AQUA-002</paylink_reference>"
            "<service_id>WATER</service_id><amount>75.00</amount>"
            "<mock_scenario>reject</mock_scenario></pay>"
        ),
    )
    assert rejected.status_code == 200
    assert b"AQUA_002" in rejected.data

    failure = client.post(
        "/pay",
        data=(
            "<pay><paylink_reference>PL-AQUA-003</paylink_reference>"
            "<mock_failure>true</mock_failure></pay>"
        ),
    )
    assert failure.status_code == 500

    settlement = client.get(f"/settlement?date={_utc_today()}")
    csv_text = settlement.get_data(as_text=True)
    assert settlement.status_code == 200
    assert "PL-AQUA-001" in csv_text
    assert "PL-AQUA-002" in csv_text
    assert "125.00" in csv_text
    assert "PL-AQUA-003" not in csv_text


def test_topupnet_returns_pending_then_sends_success_callback_and_settlement(
    monkeypatch,
) -> None:
    topupnet_mock.SETTLEMENT_RECORDS.clear()
    sent_callbacks = []

    class ImmediateThread:
        def __init__(self, target, args, daemon=True):
            self.target = target
            self.args = args

        def start(self):
            self.target(*self.args)

    monkeypatch.setattr(topupnet_mock, "Thread", ImmediateThread)
    monkeypatch.setattr(
        topupnet_mock,
        "send_callback",
        lambda callback_url, callback_data: sent_callbacks.append(
            (callback_url, callback_data)
        ),
    )
    client = topupnet_mock.app.test_client()

    response = client.post(
        "/pay",
        json={
            "paylink_reference": "PL-TOP-001",
            "service_id": "MOBILE",
            "amount": "100.00",
            "callback_url": "http://localhost:9000/mock-callback",
        },
    )

    assert response.status_code == 202
    assert response.json["status"] == "pending"
    assert response.json["paylink_reference"] == "PL-TOP-001"
    assert len(sent_callbacks) == 1
    assert sent_callbacks[0][1]["status"] == "success"
    assert sent_callbacks[0][1]["paylink_reference"] == "PL-TOP-001"

    settlement = client.get(f"/settlement?date={_utc_today()}")
    assert "PL-TOP-001" in settlement.get_data(as_text=True)
    assert "100.00" in settlement.get_data(as_text=True)


def test_topupnet_rejected_callback_and_external_callback_blocked(monkeypatch) -> None:
    topupnet_mock.SETTLEMENT_RECORDS.clear()
    sent_callbacks = []

    class ImmediateThread:
        def __init__(self, target, args, daemon=True):
            self.target = target
            self.args = args

        def start(self):
            self.target(*self.args)

    monkeypatch.setattr(topupnet_mock, "Thread", ImmediateThread)
    monkeypatch.setattr(
        topupnet_mock,
        "send_callback",
        lambda callback_url, callback_data: sent_callbacks.append(callback_data),
    )
    client = topupnet_mock.app.test_client()

    rejected = client.post(
        "/pay",
        json={
            "paylink_reference": "PL-TOP-002",
            "service_id": "MOBILE",
            "amount": "50.00",
            "callback_url": "http://127.0.0.1:9000/mock-callback",
            "mock_scenario": "reject",
        },
    )
    assert rejected.status_code == 202
    assert sent_callbacks[-1]["status"] == "failed"
    assert sent_callbacks[-1]["paylink_reference"] == "PL-TOP-002"

    blocked = client.post(
        "/pay",
        json={
            "paylink_reference": "PL-TOP-003",
            "callback_url": "https://example.com/callback",
        },
    )
    assert blocked.status_code == 400

    settlement = client.get(f"/settlement?date={_utc_today()}")
    assert "PL-TOP-002" in settlement.get_data(as_text=True)
    assert "PL-TOP-003" not in settlement.get_data(as_text=True)


def test_topupnet_rejects_payment_without_paylink_reference() -> None:
    client = topupnet_mock.app.test_client()
    response = client.post(
        "/pay",
        json={"callback_url": "http://localhost:9000/mock-callback"},
    )
    assert response.status_code == 400
    assert response.json["message"] == "paylink_reference is required"


def test_settlement_endpoint_rejects_invalid_date() -> None:
    response = electroco_mock.app.test_client().get("/settlement?date=14-12-2026")
    assert response.status_code == 400


def test_topupnet_intentional_failure_switch() -> None:
    topupnet_mock.SETTLEMENT_RECORDS.clear()
    client = topupnet_mock.app.test_client()
    response = client.post(
        "/pay?fail=true",
        json={
            "paylink_reference": "PL-TOP-FAIL",
            "callback_url": "http://localhost:9000/mock-callback",
        },
    )
    assert response.status_code == 500
    assert topupnet_mock.SETTLEMENT_RECORDS == []


def test_all_mock_health_endpoints() -> None:
    assert electroco_mock.app.test_client().get("/health").json == {"status": "ok"}
    assert aquaco_mock.app.test_client().get("/health").json == {"status": "ok"}
    assert topupnet_mock.app.test_client().get("/health").json == {"status": "ok"}
