"""ElectroCo local REST/JSON mock. Run: python mock_billers/electroco_mock.py"""

import os
from uuid import uuid4

from flask import Flask, jsonify, request

app = Flask(__name__)


def response_for(data: dict):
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
        return jsonify(
            status="rejected",
            message="Payment rejected by ElectroCo",
        )

    return jsonify(
        status="success",
        message="ElectroCo request completed",
        transaction_id=f"ECO-{uuid4().hex[:10]}",
        reference="ELECTROCO-MOCK",
    )


@app.post("/inquire")
def inquire():
    return response_for(request.get_json(silent=True) or {})


@app.post("/pay")
def pay():
    return response_for(request.get_json(silent=True) or {})


if __name__ == "__main__":
    app.run(
        host=os.getenv("MOCK_HOST", "127.0.0.1"),
        port=5001,
        debug=False,
        threaded=True,
    )
