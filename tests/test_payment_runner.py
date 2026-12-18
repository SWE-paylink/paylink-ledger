from app.payments import runner


def test_the_runner_ticks_the_requested_number_of_times(monkeypatch):
    ticks, sleeps = [], []
    monkeypatch.setattr(runner, "run_once", lambda *args: ticks.append(1))
    runner.run_forever(None, None, None, interval=5, sleep=sleeps.append, ticks=3)
    assert len(ticks) == 3
    assert sleeps == [5, 5, 5]


def test_a_failing_tick_is_logged_and_the_loop_goes_on(monkeypatch, caplog):
    attempts = []

    def flaky(*args):
        attempts.append(1)
        if len(attempts) == 1:
            raise RuntimeError("database down")

    monkeypatch.setattr(runner, "run_once", flaky)
    runner.run_forever(None, None, None, sleep=lambda seconds: None, ticks=2)
    assert len(attempts) == 2
    assert "Payment runner tick failed" in caplog.text


def test_the_signer_is_stable_and_depends_on_the_payload():
    sign = runner.hmac_signer("key")
    assert sign({"a": 1}) == sign({"a": 1})
    assert sign({"a": 1}) != sign({"a": 2})
    assert len(sign({"a": 1})) == 64


def test_the_factory_has_all_supported_biller_adapters():
    assert set(runner.build_adapter_factory().adapters) == {
        "electroco",
        "aquaco",
        "topupnet",
    }
