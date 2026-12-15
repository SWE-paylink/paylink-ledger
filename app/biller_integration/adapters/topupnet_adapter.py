"""TopUpNet REST/JSON adapter with a simple callback handler."""

from typing import Any

import requests

from app.biller_integration.interfaces.biller_adapter import BillerAdapter
from app.biller_integration.schemas.biller_responses import BillerResponse, BillerStatus


class TopUpNetAdapter(BillerAdapter):
    def __init__(self, base_url: str, session: requests.Session | None = None, timeout: int = 10):
        self.base_url = base_url.rstrip("/")
        self.session = session or requests.Session()
        self.timeout = timeout

    def _request(self, path: str, data: dict[str, Any]) -> BillerResponse:
        try:
            response = self.session.post(
                f"{self.base_url}/{path}", json=data, timeout=self.timeout
            )
            response.raise_for_status()
            body = response.json()
            status = str(body.get("status", "accepted")).lower()

            if status in ("success", "completed"):
                result_status = BillerStatus.SUCCESS
            elif status in ("failed", "failure", "rejected"):
                result_status = BillerStatus.FAILURE
            else:
                result_status = BillerStatus.PENDING

            return BillerResponse(
                result_status,
                str(body.get("message", status)),
                transaction_id=body.get("transaction_id"),
                biller_reference=body.get("reference"),
                paylink_reference=body.get("paylink_reference"),
            )
        except requests.Timeout:
            return BillerResponse(BillerStatus.PENDING, "TopUpNet request timed out")
        except (requests.RequestException, ValueError, TypeError) as exc:
            return BillerResponse(BillerStatus.FAILURE, f"TopUpNet error: {exc}")

    def inquire(self, service_id: str, customer_inputs: dict[str, Any]) -> BillerResponse:
        return self._request("inquire", {"service_id": service_id, **customer_inputs})

    def pay(self, payment_data: dict[str, Any]) -> BillerResponse:
        return self._request("pay", payment_data)

    def process_callback(self, callback: dict[str, Any]) -> BillerResponse:
        """Translate callback data; Payment Processing owns state changes and idempotency."""
        status = str(callback.get("status", "")).lower()
        if status in ("success", "completed"):
            result_status = BillerStatus.SUCCESS
        elif status in ("failed", "failure", "rejected"):
            result_status = BillerStatus.FAILURE
        else:
            result_status = BillerStatus.PENDING

        return BillerResponse(
            result_status,
            str(callback.get("message", status or "Callback received")),
            transaction_id=callback.get("transaction_id"),
            biller_reference=callback.get("reference"),
            paylink_reference=callback.get("paylink_reference"),
        )
