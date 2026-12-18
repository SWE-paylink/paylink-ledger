def adapter_for_payment_factory(session, adapter_factory):
    raise NotImplementedError


def process_funds_held_payments(session, adapter_factory, broker=None):
    raise NotImplementedError