"""ElectroCo local REST/JSON mock. Run: python mock_billers/electroco_mock.py"""

import os
from uuid import uuid4

from flask import Flask, jsonify, request

from mock_billers.settlement import create_settlement_record, settlement_csv_response

app = Flask(__name__)
SETTLEMENT_RECORDS: list[dict[str, str]] = []


def response_for(data: dict, *, is_payment: bool = False):
    """Return success, rejection, or an intentional server error."""
    scenario = str(data.get("mock_scenario", "")).lower()
    should_fail = (
        request.args.get("fail") == "true"
        or str(data.get("mock_failure", "")).lower() == "true"
        or scenario == "failure"
    )
    if should_fail:
        return jsonify(
            status="failure",
            message="Intentional ElectroCo mock error",
        ), 500

    if scenario in ("reject", "rejected"):
        transaction_id = f"ECO-{uuid4().hex[:10]}"
        if is_payment:
            SETTLEMENT_RECORDS.append(
                create_settlement_record(data, transaction_id, "REJECTED")
            )
        return jsonify(
            status="rejected",
            message="Payment rejected by ElectroCo",
            transaction_id=transaction_id,
            reference="ELECTROCO-MOCK",
            paylink_reference=data.get("paylink_reference"),
        )

    transaction_id = f"ECO-{uuid4().hex[:10]}"
    if is_payment:
        SETTLEMENT_RECORDS.append(
            create_settlement_record(data, transaction_id, "SETTLED")
        )

    return jsonify(
        status="success",
        message="ElectroCo request completed",
        transaction_id=transaction_id,
        reference="ELECTROCO-MOCK",
        paylink_reference=data.get("paylink_reference"),
    )


@app.get("/health")
def health():
    return jsonify(status="ok")


@app.post("/inquire")
def inquire():
    return response_for(request.get_json(silent=True) or {})


@app.post("/pay")
def pay():
    data = request.get_json(silent=True) or {}
    if not data.get("paylink_reference"):
        return jsonify(status="failure", message="paylink_reference is required"), 400
    return response_for(data, is_payment=True)


@app.get("/settlement")
def settlement():
    return settlement_csv_response(SETTLEMENT_RECORDS, request.args.get("date"))


if __name__ == "__main__":
    app.run(
        host=os.getenv("MOCK_HOST", "127.0.0.1"),
        port=5001,
        debug=False,
        threaded=True,
    )
