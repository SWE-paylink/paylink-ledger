"""Tests for the AquaCo XML-over-HTTP adapter."""

from unittest.mock import Mock

import requests
from xml.etree import ElementTree as ET

from app.biller_integration.adapters.aquaco_adapter import AquaCoAdapter
from app.biller_integration.schemas.biller_responses import BillerStatus


def make_adapter():
    session = Mock()
    adapter = AquaCoAdapter("https://aquaco.test", session=session)
    return adapter, session


def test_inquire_sends_xml_and_parses_success_response():
    adapter, session = make_adapter()
    response = Mock()
    response.text = (
        "<response><code>0</code><message>Bill found</message>"
        "<transaction_id>AQ-123</transaction_id></response>"
    )
    session.post.return_value = response

    result = adapter.inquire("water", {"account_number": "7788"})

    assert result.status == BillerStatus.SUCCESS
    assert result.transaction_id == "AQ-123"
    request = session.post.call_args
    assert request.args[0] == "https://aquaco.test/inquire"
    assert request.kwargs["headers"]["Content-Type"] == "text/xml"
    sent_xml = ET.fromstring(request.kwargs["data"])
    assert sent_xml.tag == "inquire"
    assert sent_xml.findtext("service_id") == "water"
    assert sent_xml.findtext("account_number") == "7788"


def test_known_aquaco_error_code_becomes_failure():
    adapter, session = make_adapter()
    response = Mock()
    response.text = (
        "<response><code>AQUA_001</code><message>Original message</message></response>"
    )
    session.post.return_value = response

    result = adapter.pay({"account_number": "not-found"})

    assert result.status == BillerStatus.FAILURE
    assert result.message == "Customer not found"


def test_pending_aquaco_response_stays_pending():
    adapter, session = make_adapter()
    response = Mock()
    response.text = "<response><code>PENDING</code><message>Processing</message></response>"
    session.post.return_value = response

    result = adapter.pay({"account_number": "7788"})

    assert result.status == BillerStatus.PENDING


def test_timeout_returns_pending():
    adapter, session = make_adapter()
    session.post.side_effect = requests.Timeout("request timed out")

    result = adapter.pay({"account_number": "7788"})

    assert result.status == BillerStatus.PENDING
    assert "timed out" in result.message
