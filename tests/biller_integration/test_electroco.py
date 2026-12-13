"""Tests for the ElectroCo REST/JSON adapter."""

from unittest.mock import Mock

import requests

from app.biller_integration.adapters.electroco_adapter import ElectroCoAdapter
from app.biller_integration.schemas.biller_responses import BillerStatus


def make_adapter():
    session = Mock()
    adapter = ElectroCoAdapter(
        base_url="https://electroco.test",
        signer=lambda payload: "test-signature",
        session=session,
    )
    return adapter, session


def test_pay_sends_json_and_converts_egp_to_piasters():
    adapter, session = make_adapter()
    response = Mock()
    response.json.return_value = {
        "status": "success",
        "message": "Payment completed",
        "transaction_id": "EC-123",
    }
    session.post.return_value = response

    result = adapter.pay({"amount": "12.50", "customer_id": "C-1"})

    assert result.status == BillerStatus.SUCCESS
    assert result.transaction_id == "EC-123"
    session.post.assert_called_once()
    request = session.post.call_args
    assert request.args[0] == "https://electroco.test/pay"
    assert request.kwargs["json"]["amount_piasters"] == 1250
    assert "amount" not in request.kwargs["json"]
    assert request.kwargs["headers"]["X-Signature"] == "test-signature"


def test_inquire_sends_service_id_and_customer_inputs():
    adapter, session = make_adapter()
    response = Mock()
    response.json.return_value = {"status": "success", "message": "Bill found"}
    session.post.return_value = response

    result = adapter.inquire("electricity", {"account_number": "12345"})

    assert result.status == BillerStatus.SUCCESS
    assert session.post.call_args.kwargs["json"] == {
        "service_id": "electricity",
        "account_number": "12345",
    }


def test_http_error_returns_failure():
    adapter, session = make_adapter()
    session.post.return_value.raise_for_status.side_effect = requests.HTTPError("server error")

    result = adapter.pay({"amount": "5.00"})

    assert result.status == BillerStatus.FAILURE
    assert "ElectroCo error" in result.message


def test_timeout_returns_pending():
    adapter, session = make_adapter()
    session.post.side_effect = requests.Timeout("request timed out")

    result = adapter.pay({"amount": "5.00"})

    assert result.status == BillerStatus.PENDING
    assert "timed out" in result.message


def test_invalid_json_returns_failure():
    adapter, session = make_adapter()
    session.post.return_value.json.side_effect = ValueError("invalid JSON")

    result = adapter.pay({"amount": "5.00"})

    assert result.status == BillerStatus.FAILURE
    assert "ElectroCo error" in result.message
