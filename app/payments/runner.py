def hmac_signer(secret):
    raise NotImplementedError


def build_adapter_factory():
    raise NotImplementedError


def run_once(session_factory, adapter_factory, broker_factory):
    raise NotImplementedError


def run_forever(session_factory, adapter_factory, broker_factory, interval=5, sleep=None, ticks=None):
    raise NotImplementedError