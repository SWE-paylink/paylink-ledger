"""The factory accepts a new adapter without modifying existing adapters."""

from typing import Any

from app.biller_integration.factory.adapter_factory import AdapterFactory
from app.biller_integration.interfaces.biller_adapter import BillerAdapter
from app.biller_integration.schemas.biller_responses import BillerResponse, BillerStatus


class NewBillerAdapter(BillerAdapter):
    def inquire(self, service_id: str, customer_inputs: dict[str, Any]) -> BillerResponse:
        return BillerResponse(BillerStatus.SUCCESS, "new biller inquiry")

    def pay(self, payment_data: dict[str, Any]) -> BillerResponse:
        return BillerResponse(BillerStatus.SUCCESS, "new biller payment")


def test_new_biller_can_be_registered_through_factory_configuration() -> None:
    adapter = NewBillerAdapter()
    factory = AdapterFactory({"electroco": adapter, "newbiller": adapter})

    assert factory.get_adapter("NEWBILLER") is adapter
    assert factory.get_adapter("electroco") is adapter
