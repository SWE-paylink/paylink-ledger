"""ElectroCo REST/JSON adapter.

The endpoint paths and JSON field names below are placeholders until the team
confirms the ElectroCo mock-server contract. The signer is supplied by the caller
because the project brief does not specify the signing algorithm or key format.
"""

from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Callable

import requests

from app.biller_integration.interfaces.biller_adapter import BillerAdapter
from app.biller_integration.schemas.biller_responses import BillerResponse, BillerStatus


class ElectroCoAdapter(BillerAdapter):
    def __init__(
        self,
        base_url: str,
        signer: Callable[[dict[str, Any]], str],
        session: requests.Session | None = None,
        timeout: int = 10,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.signer = signer
        self.session = session or requests.Session()
        self.timeout = timeout

    def _request(self, path: str, data: dict[str, Any]) -> BillerResponse:
        try:
            # Convert EGP to piasters for the ElectroCo V2 API.
            payload = dict(data)
            if "amount" in payload:
                payload["amount_piasters"] = int(
                    (Decimal(str(payload.pop("amount"))) * 100).quantize(
                        Decimal("1"), rounding=ROUND_HALF_UP
                    )
                )

            signature = self.signer(payload)
            response = self.session.post(
                f"{self.base_url}/{path}",
                json=payload,
                headers={"X-Signature": signature},
                timeout=self.timeout,
            )
            response.raise_for_status()
            body = response.json()

            status = str(body.get("status", "")).lower()
            if status in ("success", "completed"):
                result_status = BillerStatus.SUCCESS
            elif status in ("pending", "processing", "accepted"):
                result_status = BillerStatus.PENDING
            else:
                result_status = BillerStatus.FAILURE

            return BillerResponse(
                status=result_status,
                message=str(body.get("message", status or "ElectroCo response")),
                transaction_id=body.get("transaction_id"),
                biller_reference=body.get("reference"),
                paylink_reference=body.get("paylink_reference"),
            )
        except requests.Timeout:
            return BillerResponse(BillerStatus.PENDING, "ElectroCo request timed out")
        except (requests.RequestException, ValueError, TypeError) as exc:
            return BillerResponse(BillerStatus.FAILURE, f"ElectroCo error: {exc}")

    def inquire(self, service_id: str, customer_inputs: dict[str, Any]) -> BillerResponse:
        return self._request("inquire", {"service_id": service_id, **customer_inputs})

    def pay(self, payment_data: dict[str, Any]) -> BillerResponse:
        return self._request("pay", payment_data)
