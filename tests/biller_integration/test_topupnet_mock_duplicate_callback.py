"""The TopUpNet mock can deliberately deliver the same callback twice."""

from mock_billers import topupnet_mock


def test_topupnet_mock_can_deliver_duplicate_callback(monkeypatch) -> None:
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
            (callback_url, callback_data.copy())
        ),
    )

    response = topupnet_mock.app.test_client().post(
        "/pay",
        json={
            "paylink_reference": "PL-HC6-MOCK-001",
            "service_id": "MOBILE",
            "amount": "100.00",
            "callback_url": "http://localhost:9000/mock-callback",
            "mock_duplicate_callback": True,
        },
    )

    assert response.status_code == 202
    assert response.json["callback_attempts"] == 2
    assert len(sent_callbacks) == 2
    assert sent_callbacks[0] == sent_callbacks[1]
    assert sent_callbacks[0][1]["paylink_reference"] == "PL-HC6-MOCK-001"
