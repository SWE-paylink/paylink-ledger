"""TopUpNet local REST/JSON mock with delayed callbacks.
Run: python mock_billers/topupnet_mock.py
"""
from threading import Thread
from time import sleep
from urllib.parse import urlparse
from uuid import uuid4

import requests
from flask import Flask, jsonify, request

app = Flask(__name__)

def is_local_callback(url):
    # Keep this mock from making requests to public/external addresses.
    parsed = urlparse(url)
    return parsed.scheme == "http" and parsed.hostname in ("127.0.0.1", "localhost", "::1")

def send_callback(callback_url, callback_data):
    # Send the final payment result one second after the initial response.
    sleep(1)
    try:
        response = requests.post(callback_url, json=callback_data, timeout=5)
        response.raise_for_status()
        print(f"TopUpNet callback sent to {callback_url}")
    except requests.RequestException as exc:
        print(f"Could not send TopUpNet callback: {exc}")

@app.post("/inquire")
def inquire():
    data = request.get_json(silent=True) or {}
    if request.args.get("fail") == "true" or str(data.get("mock_failure", "")).lower() == "true":
        return jsonify(status="failure", message="Intentional TopUpNet mock error"), 500
    return jsonify(status="success", message="TopUpNet inquiry completed",
                    reference="TOPUPNET-MOCK")

@app.post("/test-callback")
def test_callback():
    # Handy local receiver so you can see the callback before Payment Processing is integrated.
    print("Callback received:", request.get_json(silent=True))
    return jsonify(received=True)

@app.post("/pay")
def pay():
    data = request.get_json(silent=True) or {}
    scenario = str(data.get("mock_scenario", "success")).lower()

    # This switch simulates a server error before the payment is accepted.
    if (request.args.get("fail") == "true"
            or str(data.get("mock_failure", "")).lower() == "true"
            or scenario == "failure"):
        return jsonify(status="failure", message="Intentional TopUpNet mock error"), 500

    callback_url = data.get("callback_url")
    if not callback_url:
        return jsonify(status="failure", message="callback_url is required"), 400
    if not is_local_callback(callback_url):
        return jsonify(status="failure",
                       message="callback_url must point to localhost"), 400

    transaction_id = f"TOP-{uuid4().hex[:10]}"
    if scenario in ("reject", "rejected"):
        final_status, final_message = "failed", "Payment rejected by TopUpNet"
    else:
        final_status, final_message = "success", "TopUpNet payment completed"

    callback_data = {
        "status": final_status,
        "message": final_message,
        "transaction_id": transaction_id,
        "reference": "TOPUPNET-MOCK",
    }
    Thread(target=send_callback, args=(callback_url, callback_data), daemon=True).start()

    # TopUpNet's first response is pending. The final state comes in the callback.
    return jsonify(status="pending", message="Waiting for callback",
                   transaction_id=transaction_id, reference="TOPUPNET-MOCK"), 202

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5003, debug=False, threaded=True)
