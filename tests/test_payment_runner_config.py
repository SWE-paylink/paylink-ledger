from app.biller_integration.adapters.aquaco_adapter import AquaCoAdapter
from app.biller_integration.adapters.electroco_adapter import ElectroCoAdapter
from app.biller_integration.adapters.topupnet_adapter import TopUpNetAdapter
from app.payments.runner import build_adapter_factory


def test_payment_worker_configures_all_supported_billers(monkeypatch):
    monkeypatch.setenv("ELECTROCO_URL", "http://electro.test")
    monkeypatch.setenv("AQUACO_URL", "http://aqua.test")
    monkeypatch.setenv("TOPUPNET_URL", "http://topup.test")

    factory = build_adapter_factory()

    assert isinstance(factory.get_adapter("ElectroCo"), ElectroCoAdapter)
    assert isinstance(factory.get_adapter("AquaCo"), AquaCoAdapter)
    assert isinstance(factory.get_adapter("TopUpNet"), TopUpNetAdapter)
