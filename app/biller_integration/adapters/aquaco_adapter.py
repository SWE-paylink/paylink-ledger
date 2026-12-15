"""AquaCo SOAP-style XML adapter.

The XML element names and endpoint paths are simple placeholders. Replace them
with the exact examples supplied by the AquaCo mock API.
"""

from typing import Any
from xml.etree import ElementTree as ET

import requests

from app.biller_integration.interfaces.biller_adapter import BillerAdapter
from app.biller_integration.schemas.biller_responses import BillerResponse, BillerStatus


class AquaCoAdapter(BillerAdapter):
    # Update these values when AquaCo supplies its official error-code list.
    ERROR_MESSAGES = {"AQUA_001": "Customer not found", "AQUA_002": "Payment rejected"}

    def __init__(self, base_url: str, session: requests.Session | None = None, timeout: int = 10):
        self.base_url = base_url.rstrip("/")
        self.session = session or requests.Session()
        self.timeout = timeout

    def _request(self, action: str, data: dict[str, Any]) -> BillerResponse:
        root = ET.Element(action)
        for key, value in data.items():
            ET.SubElement(root, key).text = str(value)
        xml_body = ET.tostring(root, encoding="unicode")

        try:
            response = self.session.post(
                f"{self.base_url}/{action}",
                data=xml_body,
                headers={"Content-Type": "text/xml"},
                timeout=self.timeout,
            )
            response.raise_for_status()
            result = ET.fromstring(response.text)
            code = result.findtext("code", default="")
            message = result.findtext("message", default="AquaCo response")
            transaction_id = result.findtext("transaction_id")
            paylink_reference = result.findtext("paylink_reference")

            if code in ("0", "SUCCESS"):
                status = BillerStatus.SUCCESS
            elif code in ("PENDING", "PROCESSING"):
                status = BillerStatus.PENDING
            else:
                status = BillerStatus.FAILURE
                message = self.ERROR_MESSAGES.get(code, message)

            return BillerResponse(
                status,
                message,
                transaction_id=transaction_id,
                paylink_reference=paylink_reference,
            )
        except requests.Timeout:
            return BillerResponse(BillerStatus.PENDING, "AquaCo request timed out")
        except (requests.RequestException, ET.ParseError) as exc:
            return BillerResponse(BillerStatus.FAILURE, f"AquaCo error: {exc}")

    def inquire(self, service_id: str, customer_inputs: dict[str, Any]) -> BillerResponse:
        return self._request("inquire", {"service_id": service_id, **customer_inputs})

    def pay(self, payment_data: dict[str, Any]) -> BillerResponse:
        return self._request("pay", payment_data)
