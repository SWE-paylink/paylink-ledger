"""Fast Flask tests for the local mock billers; no real network calls are made."""

from mock_billers import aquaco_mock, electroco_mock, topupnet_mock


def test_electroco_mock_success_rejection_and_failure() -> None:
    client = electroco_mock.app.test_client()

    success = client.post("/pay", json={})
    assert success.status_code == 200
    assert success.json["status"] == "success"

    rejected = client.post("/pay", json={"mock_scenario": "reject"})
    assert rejected.status_code == 200
    assert rejected.json["status"] == "rejected"

    failure = client.post("/pay", json={"mock_failure": True})
    assert failure.status_code == 500


def test_aquaco_mock_success_aqua_error_and_failure() -> None:
    client = aquaco_mock.app.test_client()

    success = client.post("/pay", data="<pay><amount>125.00</amount></pay>")
    assert success.status_code == 200
    assert b"<code>0</code>" in success.data

    rejected = client.post(
        "/pay",
        data="<pay><mock_scenario>reject</mock_scenario></pay>",
    )
    assert rejected.status_code == 200
    assert b"AQUA_002" in rejected.data

    failure = client.post(
        "/pay",
        data="<pay><mock_failure>true</mock_failure></pay>",
    )
    assert failure.status_code == 500


def test_topupnet_returns_pending_then_sends_success_callback(monkeypatch) -> None:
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
        json={"callback_url": "http://localhost:9000/mock-callback"},
    )

    assert response.status_code == 202
    assert response.json["status"] == "pending"
    assert len(sent_callbacks) == 1
    assert sent_callbacks[0][1]["status"] == "success"


def test_topupnet_rejected_callback_and_external_callback_blocked(monkeypatch) -> None:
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
            "callback_url": "http://127.0.0.1:9000/mock-callback",
            "mock_scenario": "reject",
        },
    )
    assert rejected.status_code == 202
    assert sent_callbacks[-1]["status"] == "failed"

    blocked = client.post(
        "/pay",
        json={"callback_url": "https://example.com/callback"},
    )
    assert blocked.status_code == 400


def test_topupnet_intentional_failure_switch() -> None:
    client = topupnet_mock.app.test_client()
    response = client.post(
        "/pay?fail=true",
        json={"callback_url": "http://localhost:9000/callback"},
    )
    assert response.status_code == 500
