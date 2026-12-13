"""AquaCo local SOAP-style XML mock. Run: python mock_billers/aquaco_mock.py"""

import os
from uuid import uuid4
from xml.etree import ElementTree as ET

from flask import Flask, Response, request

app = Flask(__name__)


def xml_response(
    code: str,
    message: str,
    transaction_id: str = "",
    http_status: int = 200,
) -> Response:
    """Build a simple XML response understood by the AquaCo adapter."""
    root = ET.Element("response")
    ET.SubElement(root, "code").text = code
    ET.SubElement(root, "message").text = message
    if transaction_id:
        ET.SubElement(root, "transaction_id").text = transaction_id
    return Response(
        ET.tostring(root, encoding="unicode"),
        status=http_status,
        content_type="text/xml; charset=utf-8",
    )


def handle_request() -> Response:
    try:
        root = ET.fromstring(request.data)
    except ET.ParseError:
        return xml_response(
            "INVALID_XML",
            "Invalid XML request",
            http_status=400,
        )

    scenario = (root.findtext("mock_scenario") or "").lower()
    fail_in_body = (root.findtext("mock_failure") or "").lower() == "true"
    if request.args.get("fail") == "true" or fail_in_body or scenario == "failure":
        return xml_response(
            "MOCK_ERROR",
            "Intentional AquaCo mock error",
            http_status=500,
        )

    if scenario in ("reject", "rejected"):
        return xml_response("AQUA_002", "Payment rejected by AquaCo")

    return xml_response(
        "0",
        "AquaCo request completed",
        transaction_id=f"AQUA-{uuid4().hex[:10]}",
    )


@app.post("/inquire")
def inquire():
    return handle_request()


@app.post("/pay")
def pay():
    return handle_request()


if __name__ == "__main__":
    app.run(
        host=os.getenv("MOCK_HOST", "127.0.0.1"),
        port=5002,
        debug=False,
        threaded=True,
    )
