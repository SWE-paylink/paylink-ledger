# Hard cases and their automated tests

Brief section 2.7 requires at least one automated test for each of the 8 hard cases.

| # | Situation | Owner | Test file and test name | Status |
|---|---|---|---|---|
| 1 | Duplicate request, same idempotency key | Person 2 | `tests/test_payment_service.py::test_same_idempotency_key_returns_the_original_payment`, `tests/test_payment_service.py::test_reusing_key_for_different_request_is_rejected` | passing in CI |
| 2 | Biller timeout becomes Unknown | Person 2 | `tests/test_payment_service.py::test_pending_biller_call_becomes_unknown_and_keeps_hold`, `tests/test_payment_service.py::test_unknown_payment_resolves_to_completed_and_charges_hold`, `tests/test_payment_service.py::test_unknown_payment_resolves_to_failed_and_releases_hold` | passing locally; CI after push |
| 3 | AquaCo refuses with an error code | Person 3 | (owner fills in) | pending |
| 4 | Two simultaneous payments, balance covers one | Person 1 | `tests/test_hard_case_4_concurrency.py::test_two_simultaneous_payments_balance_covers_one` | passing in CI |
| 5 | SMS provider down | Person 4 | `tests/test_notification_consumer.py::test_sms_provider_down_does_not_stop_push_or_the_payment`, `tests/test_notification_handler.py::test_sms_provider_down_does_not_stop_push`, `tests/test_notification_retry.py::test_marked_undelivered_after_three_retries` | passing in CI |
| 6 | Duplicate TopUpNet callback | Person 3 | `tests/biller_integration/test_topupnet_hard_case.py::test_duplicate_topupnet_success_callback_charges_ledger_once` | P3 component test; P2 endpoint integration pending |
| 7 | Settlement file disagrees with PayLink records | Person 4 | `tests/test_reconciliation.py::test_hard_case_7_failed_payment_listed_in_the_file_is_flagged` and the other tests in `tests/test_reconciliation.py` | passing in CI (the engine only; not yet run on the real payments table) |
| 8 | New biller added, no other module touched | Person 3 | (owner fills in) | pending |

## Hard case 4 in detail

- Main test: balance 100.00, two payments of 80.00 released at the same instant by a barrier, repeated for 15 rounds. Exactly one hold succeeds and the other is refused with `InsufficientFundsError`. The balance ends at available 20.00 and held 80.00.
- Related tests cover many wallets in parallel, top-ups mixed with holds, release against charge, simultaneous full refunds, simultaneous refund requests, and simultaneous approvals.
- Tests check NFR-1 (no negative balance or double charge) and NFR-5 (every ledger entry has an audit record).
- The concurrency behavior uses PostgreSQL row locks (`SELECT ... FOR UPDATE`) and is exercised in CI with PostgreSQL.

## Hard case 5 in detail

- The SMS channel fails on every attempt. A `PaymentCompleted` event is published through an in-memory broker. Publishing still succeeds, SMS is attempted four times (the first attempt plus three retries), and push delivery still succeeds.
- Related tests cover retry behavior, completed/failed/unknown event handling, and malformed messages.
- A CI step publishes a demo payment event through real RabbitMQ and checks that the notification worker logs the SMS and push messages.
- Notification results are persisted in the `notifications` and `notification_attempts` tables. Unit tests verify delivered and undelivered results and attempt history; provider-down behavior is tested with fake channels.

## Hard case 6 in detail

- TopUpNet uses `paylink_reference` as the idempotency key for its terminal callback.
- `TopUpNetCallbackReceipt` stores the first terminal callback under a database UNIQUE constraint. The receipt is durable across application restarts and works across multiple application workers.
- `process_topupnet_callback_once()` invokes the supplied payment/ledger handler only for the first callback. A duplicate increments `duplicate_count` and returns `False`; a duplicate with a different payload is also recorded and is not applied.
- The receipt and the supplied handler's database changes use the same SQLAlchemy Session/transaction. If the handler fails, the transaction rolls back and the callback can be retried.
- The mock can send the same callback twice when `/pay` receives `mock_duplicate_callback: true`; default behavior remains one callback.
- P3 component test: `tests/biller_integration/test_topupnet_hard_case.py::test_duplicate_topupnet_success_callback_charges_ledger_once`.
- Concurrent PostgreSQL test: `tests/biller_integration/test_topupnet_hard_case.py::test_concurrent_duplicate_topupnet_callbacks_charge_once`.
- P2 must call this helper from the actual callback endpoint, update Payment state and settle the hold in the same Session, and publish the payment event only when the helper returns `True`. Until that route-level integration exists, this hard case is not fully end-to-end complete.

## Hard case 7 in detail

- Main test: PayLink has a payment as Failed, and the settlement file lists the same reference as settled. The reconciliation flags it as `settled_but_not_paid`, counts it as a discrepancy for support to review, and proposes no change.
- Related tests (same file): matched payment, Unknown payment settled or missing from the file of its day, a payment sent after the file day (not judged yet), a payment waiting for a callback, a record with no payment (flagged, nothing created), a different amount, a Completed payment missing from the file, a reference listed twice, and CSV parsing with exact amounts.
- Not covered yet: the engine is tested with a fake payment object, not with the real payments table. Applying the proposals (state changes and ledger movements) and saving the report in the database are not built yet.