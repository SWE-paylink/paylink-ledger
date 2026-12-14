"""AquaCo local SOAP-style XML mock. Run: python mock_billers/aquaco_mock.py"""

import os
from uuid import uuid4
from xml.etree import ElementTree as ET

from flask import Flask, Response, jsonify, request

from mock_billers.settlement import create_settlement_record, settlement_csv_response

app = Flask(__name__)
SETTLEMENT_RECORDS: list[dict[str, str]] = []


def xml_response(
    code: str,
    message: str,
    transaction_id: str = "",
    paylink_reference: str = "",
    http_status: int = 200,
) -> Response:
    """Build a simple XML response understood by the AquaCo adapter."""
    root = ET.Element("response")
    ET.SubElement(root, "code").text = code
    ET.SubElement(root, "message").text = message
    if transaction_id:
        ET.SubElement(root, "transaction_id").text = transaction_id
    if paylink_reference:
        ET.SubElement(root, "paylink_reference").text = paylink_reference
    return Response(
        ET.tostring(root, encoding="unicode"),
        status=http_status,
        content_type="text/xml; charset=utf-8",
    )


def handle_request(*, is_payment: bool = False) -> Response:
    try:
        root = ET.fromstring(request.data)
    except ET.ParseError:
        return xml_response(
            "INVALID_XML",
            "Invalid XML request",
            http_status=400,
        )

    data = {child.tag: child.text or "" for child in root}
    paylink_reference = data.get("paylink_reference", "")
    if is_payment and not paylink_reference:
        return xml_response(
            "INVALID_REQUEST",
            "paylink_reference is required",
            http_status=400,
        )

    scenario = (data.get("mock_scenario") or "").lower()
    fail_in_body = (data.get("mock_failure") or "").lower() == "true"
    if request.args.get("fail") == "true" or fail_in_body or scenario == "failure":
        return xml_response(
            "MOCK_ERROR",
            "Intentional AquaCo mock error",
            http_status=500,
        )

    if scenario in ("reject", "rejected"):
        transaction_id = f"AQUA-{uuid4().hex[:10]}"
        if is_payment:
            SETTLEMENT_RECORDS.append(
                create_settlement_record(data, transaction_id, "REJECTED")
            )
        return xml_response(
            "AQUA_002",
            "Payment rejected by AquaCo",
            transaction_id=transaction_id,
            paylink_reference=paylink_reference,
        )

    transaction_id = f"AQUA-{uuid4().hex[:10]}"
    if is_payment:
        SETTLEMENT_RECORDS.append(
            create_settlement_record(data, transaction_id, "SETTLED")
        )

    return xml_response(
        "0",
        "AquaCo request completed",
        transaction_id=transaction_id,
        paylink_reference=paylink_reference,
    )


@app.get("/health")
def health():
    return jsonify(status="ok")


@app.post("/inquire")
def inquire():
    return handle_request()


@app.post("/pay")
def pay():
    return handle_request(is_payment=True)


@app.get("/settlement")
def settlement():
    return settlement_csv_response(SETTLEMENT_RECORDS, request.args.get("date"))


if __name__ == "__main__":
    app.run(
        host=os.getenv("MOCK_HOST", "127.0.0.1"),
        port=5002,
        debug=False,
        threaded=True,
    )
