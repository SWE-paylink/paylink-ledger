def send_sms(customer_id, text):
    raise NotImplementedError


def send_push(customer_id, text):
    raise NotImplementedError


def build_channels():
    raise NotImplementedError


def run_worker(broker_factory, channels, attempts=10, delay=3, sleep=None):
    raise NotImplementedError