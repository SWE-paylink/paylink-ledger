"""Tests for selecting biller adapters by name."""

from unittest.mock import Mock

import pytest

from app.biller_integration.factory.adapter_factory import AdapterFactory
from app.biller_integration.interfaces.biller_adapter import BillerAdapter


def test_factory_returns_the_requested_adapter_case_insensitively():
    electroco = Mock(spec=BillerAdapter)
    aquaco = Mock(spec=BillerAdapter)
    factory = AdapterFactory({"ElectroCo": electroco, "AquaCo": aquaco})

    assert factory.get_adapter("electroco") is electroco
    assert factory.get_adapter("AQUACO") is aquaco


def test_factory_raises_clear_error_for_unknown_biller():
    factory = AdapterFactory({"ElectroCo": Mock(spec=BillerAdapter)})

    with pytest.raises(ValueError, match="Unknown biller: UnknownCo"):
        factory.get_adapter("UnknownCo")
