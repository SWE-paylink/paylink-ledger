# Pattern note: Observer (publish-subscribe) for notifications

**Owner:** Person 4  
**Module:** Notifications  
**Brief reference:** section 3.4 (suggested pattern: Observer for notifications), hard case 5, FR-22, FR-23

## 1. The problem

When a payment completes or fails, the customer must get an SMS and a push message. If Payment Processing sent these messages itself, three things would go wrong:

- A slow or broken SMS provider would slow down or break the payment (hard case 5 says the payment must still complete).
- Payment Processing would have to know every channel (SMS, push, and later email), so adding a channel would change the payment code.
- Retry logic for notifications would end up inside the payment flow.

We need Payment Processing to announce "this payment finished" without knowing who listens or what they do.

## 2. The code before

There was no earlier version in the repository: the Notifications module was built new, so there is no old code to refactor. The design we avoided looks like this (a sketch, not code from the repository):

```python
def complete_payment(payment, sms_provider, push_provider):
    payment.status = "Completed"
    sms_provider.send(payment.customer_id, "Your payment was completed.")  # a failure here breaks the payment
    push_provider.send(payment.customer_id, "Your payment was completed.")
```

[note for the report: the brief asks for "the code before". Say clearly that this module started from the Observer design, and this sketch is the alternative that was considered.]

## 3. The AI prompt and answer

**Prompt:**

```text
[PASTE your message where you asked what to build first for notifications / the event messages]
```

**Answer (summary):** the AI proposed that Payment Processing publishes an event (`PaymentCompleted`, `PaymentFailed`, `PaymentUnknown`) and that Notifications subscribes to it. It then built the pieces in small steps with TDD: event definitions with JSON conversion, a publisher, a handler that decides the message and sends it on each channel with retries, a consumer that connects the broker queue to the handler, and an adapter for RabbitMQ.

## 4. My critique of the answer

What was wrong or unnecessary:

- **Misleading name.** The AI first called the step "the event bus". Our team chose RabbitMQ as an external broker, so an in-app bus was not needed. I asked, and the AI corrected the wording.
- **An unnecessary first suggestion.** The AI suggested starting with an in-app event bus and moving to a broker later. After the team chose RabbitMQ this was dropped, and no in-app bus was built.
- **Asked for files too early.** The AI asked for the audit service files before the retry rule needed them.

Risks that remain in the final design (found during review, not solved):

- **Lost event.** If the application stops after saving a payment and before publishing its event, no notification is sent. Reconciliation still finds the payment, but the customer may get no message. An outbox table would solve it.
- **Duplicate delivery.** A broker can deliver the same message twice, so a customer could get two messages and two rows are stored.
- **Dropped message.** If the handler fails with an unexpected error, the message is rejected without being put back in the queue, so it is lost. An unreadable message is only logged.
- **Notification wording and retry gap** are simple: fixed text, and no delay between attempts.

[confirm each point against the code in `main` before submitting]

## 5. The final code

The subject (Payment Processing) publishes and does not know the observers:

```python
# app/events/publisher.py
def publish_event(event, broker, queue=PAYMENT_EVENTS_QUEUE):
    try:
        broker.publish(queue, event_to_json(event))
    except ConnectionError:
        logger.warning("Could not publish %s: broker unavailable", type(event).__name__)
        return False
    return True
```

The observer (Notifications) subscribes to the queue and reacts:

```python
# app/notifications/consumer.py
def start_notification_consumer(broker, channels, queue=PAYMENT_EVENTS_QUEUE, on_results=None):
    def on_message(body):
        try:
            handle_payment_event(body, channels, on_results)
        except UNREADABLE_EVENT_ERRORS:
            logger.warning("Ignoring an unreadable payment event")

    broker.subscribe(queue, on_message)
```

[compare both snippets with the current files in `main` and update them if they changed]

Behaviour that follows from the design:

- A failed SMS never makes `publish_event` fail, so the payment is not affected (hard case 5).
- Each channel has its own result, so a failed SMS does not stop the push message (decision 14).
- A new channel is a new entry in the `channels` dictionary of the worker; Payment Processing is not changed.

## 6. Where it lives in the repository

| Part | Folder and files | Tests |
|---|---|---|
| Event definitions and JSON | `app/events/payment_events.py` | `tests/test_payment_events.py` |
| Publisher (subject side) | `app/events/publisher.py`, `app/events/broker.py` | `tests/test_event_publisher.py` |
| RabbitMQ connection | `app/events/rabbitmq_broker.py` | `tests/test_rabbitmq_broker.py` |
| Consumer, handler, retry, storage (observer side) | `app/notifications/consumer.py`, `handler.py`, `retry.py`, `store.py`, `models.py` | `tests/test_notification_consumer.py`, `test_notification_handler.py`, `test_notification_retry.py`, `test_notification_store.py` |
| Worker (runs the observer) | `app/notifications/worker.py`, `Dockerfile.notifications`, the `notifications` service in `docker-compose.yml` | `tests/test_notification_worker.py` |
| End-to-end check with the real RabbitMQ | the step "Payment event reaches the notification worker through RabbitMQ" in `.github/workflows/ci.yml` | CI |
