"""Adapter-level coverage for AquaCo's documented rejection error code."""

from app.biller_integration.adapters.aquaco_adapter import AquaCoAdapter
from app.biller_integration.schemas.biller_responses import BillerStatus


class FakeResponse:
    text = (
        "<response><code>AQUA_002</code>"
        "<message>Payment rejected by AquaCo</message></response>"
    )

    def raise_for_status(self):
        return None


class FakeSession:
    def post(self, url, **kwargs):
        return FakeResponse()


def test_aquaco_error_code_becomes_biller_failure() -> None:
    adapter = AquaCoAdapter("http://localhost:5002", session=FakeSession())
    result = adapter.pay({"account_number": "123456"})

    assert result.status == BillerStatus.FAILURE
    assert result.message == "Payment rejected"
