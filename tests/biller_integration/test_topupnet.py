"""Tests for TopUpNet REST/JSON requests and callback translation."""

from unittest.mock import Mock

from app.biller_integration.adapters.topupnet_adapter import TopUpNetAdapter
from app.biller_integration.schemas.biller_responses import BillerStatus


def make_adapter():
    session = Mock()
    adapter = TopUpNetAdapter("https://topupnet.test", session=session)
    return adapter, session


def test_initial_accepted_payment_is_pending():
    adapter, session = make_adapter()
    response = Mock()
    response.json.return_value = {
        "status": "accepted",
        "message": "Request accepted; waiting for callback",
        "transaction_id": "TN-123",
    }
    session.post.return_value = response

    result = adapter.pay({"phone_number": "01000000000", "amount": "50.00"})

    assert result.status == BillerStatus.PENDING
    assert result.transaction_id == "TN-123"
    assert session.post.call_args.args[0] == "https://topupnet.test/pay"
    assert session.post.call_args.kwargs["json"]["amount"] == "50.00"


def test_callback_success_returns_success():
    adapter, _ = make_adapter()

    result = adapter.process_callback({
        "status": "success",
        "transaction_id": "TN-123",
        "reference": "REF-123",
    })

    assert result.status == BillerStatus.SUCCESS
    assert result.transaction_id == "TN-123"
    assert result.biller_reference == "REF-123"


def test_callback_failure_returns_failure():
    adapter, _ = make_adapter()

    result = adapter.process_callback({"status": "failed", "message": "Rejected"})

    assert result.status == BillerStatus.FAILURE
    assert result.message == "Rejected"


def test_unknown_callback_status_remains_pending():
    adapter, _ = make_adapter()

    result = adapter.process_callback({"status": "processing"})

    assert result.status == BillerStatus.PENDING
