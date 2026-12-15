"""TopUpNet local REST/JSON mock with delayed callbacks."""

import os
from threading import Thread
from time import sleep
from urllib.parse import urlparse
from uuid import uuid4

import requests
from flask import Flask, jsonify, request

from mock_billers.settlement import create_settlement_record, settlement_csv_response

app = Flask(__name__)
SETTLEMENT_RECORDS: list[dict[str, str]] = []


def allowed_callback_hosts() -> set[str]:
    """Allow localhost by default; Docker Compose can add the app service hostname."""
    hosts = {"127.0.0.1", "localhost", "::1"}
    configured = os.getenv("MOCK_ALLOWED_CALLBACK_HOSTS", "")
    hosts.update(host.strip() for host in configured.split(",") if host.strip())
    return hosts


def is_local_callback(url: str) -> bool:
    """Keep the mock from calling public/external callback addresses."""
    parsed = urlparse(url)
    return (
        parsed.scheme == "http"
        and parsed.hostname is not None
        and parsed.hostname in allowed_callback_hosts()
    )


def send_callback(callback_url: str, callback_data: dict) -> None:
    """Send one final payment result after a short delay for local testing."""
    delay = float(os.getenv("MOCK_CALLBACK_DELAY_SECONDS", "1"))
    sleep(max(0, delay))
    try:
        response = requests.post(callback_url, json=callback_data, timeout=5)
        response.raise_for_status()
        print(f"TopUpNet callback sent to {callback_url}")
    except requests.RequestException as exc:
        print(f"Could not send TopUpNet callback: {exc}")


@app.get("/health")
def health():
    return jsonify(status="ok")


@app.post("/inquire")
def inquire():
    data = request.get_json(silent=True) or {}
    if (
        request.args.get("fail") == "true"
        or str(data.get("mock_failure", "")).lower() == "true"
    ):
        return jsonify(
            status="failure",
            message="Intentional TopUpNet mock error",
        ), 500

    return jsonify(
        status="success",
        message="TopUpNet inquiry completed",
        reference="TOPUPNET-MOCK",
    )


@app.post("/test-callback")
def test_callback():
    """Temporary receiver for standalone local demonstrations."""
    print("Callback received:", request.get_json(silent=True))
    return jsonify(received=True)


@app.post("/pay")
def pay():
    data = request.get_json(silent=True) or {}
    scenario = str(data.get("mock_scenario", "success")).lower()

    should_fail = (
        request.args.get("fail") == "true"
        or str(data.get("mock_failure", "")).lower() == "true"
        or scenario == "failure"
    )
    if should_fail:
        return jsonify(
            status="failure",
            message="Intentional TopUpNet mock error",
        ), 500

    paylink_reference = data.get("paylink_reference")
    if not paylink_reference:
        return jsonify(
            status="failure",
            message="paylink_reference is required",
        ), 400

    callback_url = data.get("callback_url")
    if not callback_url:
        return jsonify(
            status="failure",
            message="callback_url is required",
        ), 400
    if not is_local_callback(callback_url):
        return jsonify(
            status="failure",
            message="callback_url host is not in the local allow-list",
        ), 400

    transaction_id = f"TOP-{uuid4().hex[:10]}"
    if scenario in ("reject", "rejected"):
        final_status = "failed"
        settlement_status = "REJECTED"
        final_message = "Payment rejected by TopUpNet"
    else:
        final_status = "success"
        settlement_status = "SETTLED"
        final_message = "TopUpNet payment completed"

    SETTLEMENT_RECORDS.append(
        create_settlement_record(data, transaction_id, settlement_status)
    )

    callback_data = {
        "status": final_status,
        "message": final_message,
        "transaction_id": transaction_id,
        "reference": "TOPUPNET-MOCK",
        "paylink_reference": paylink_reference,
    }

    # Hard Case #6 can be exercised by asking the mock to deliver the same
    # terminal callback twice. Default behavior remains a single delivery.
    duplicate_requested = str(data.get("mock_duplicate_callback", "")).lower() == "true"
    callback_attempts = 2 if duplicate_requested else 1
    for _ in range(callback_attempts):
        Thread(
            target=send_callback,
            args=(callback_url, callback_data),
            daemon=True,
        ).start()

    # The first response is pending; the final state arrives through the callback.
    return jsonify(
        status="pending",
        message="Waiting for callback",
        transaction_id=transaction_id,
        reference="TOPUPNET-MOCK",
        paylink_reference=paylink_reference,
        callback_attempts=callback_attempts,
    ), 202


@app.get("/settlement")
def settlement():
    return settlement_csv_response(SETTLEMENT_RECORDS, request.args.get("date"))


if __name__ == "__main__":
    app.run(
        host=os.getenv("MOCK_HOST", "127.0.0.1"),
        port=5003,
        debug=False,
        threaded=True,
    )
