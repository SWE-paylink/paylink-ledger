# Hard cases and their automated tests

Brief section 2.7 requires at least one automated test for each of the 8 hard cases. Each owner fills in the row of their own case.

| # | Situation | Owner | Test file and test name | Status |
|---|---|---|---|---|
| 1 | Duplicate request, same idempotency key | Person 2 | (owner fills in) | pending |
| 2 | Biller timeout becomes Unknown | Person 2 | (owner fills in) | pending |
| 3 | AquaCo refuses with an error code | Person 3 | (owner fills in) | pending |
| 4 | Two simultaneous payments, balance covers one | Person 1 | `tests/test_hard_case_4_concurrency.py::test_two_simultaneous_payments_balance_covers_one` | passing in CI |
| 5 | SMS provider down | Person 4 | (owner fills in) | pending |
| 6 | Duplicate TopUpNet callback | Person 3 | `tests/biller_integration/test_topupnet_hard_case.py::test_duplicate_topupnet_success_callback_charges_ledger_once` | P3 component test; P2 endpoint integration pending |
| 7 | Settlement file disagrees with PayLink records | Person 4 | (owner fills in) | pending |
| 8 | New biller added, no other module touched | Person 3 | (owner fills in) | pending |

## Hard case 4 in detail

- Main test: balance 100.00, two payments of 80.00 released at the same instant by a barrier, repeated for 15 rounds. Exactly one hold succeeds and the other is refused with `InsufficientFundsError` (the Rejected transition). The balance ends at available 20.00 and held 80.00.
- Related tests in the same file: many wallets in parallel, top-ups mixed with holds, release against charge, simultaneous full refunds, simultaneous refund requests, simultaneous approvals.
- Every scenario also checks NFR-1 (no negative balance, no double charge) and NFR-5 (100% of ledger entries have an audit record).
- Earlier basic tests: `tests/test_ledger_concurrency.py`.
- How it is enforced: row locks in PostgreSQL (`SELECT ... FOR UPDATE`), described in `docs/contracts.md`, section "Concurrency rules".
- Tests need a real PostgreSQL; the CI workflow starts one as a service, so they run on every push.

## Hard case 6 in detail

- TopUpNet uses `paylink_reference` as the idempotency key for its one terminal callback per payment.
- `TopUpNetCallbackReceipt` stores the first terminal callback under a database UNIQUE constraint. It is durable across application restarts and works across multiple app workers.
- `process_topupnet_callback_once()` calls the supplied payment/ledger handler only for the first callback. A duplicate increments `duplicate_count` and returns `False`; a duplicate with a different payload also increments `conflicting_duplicate_count` and is not applied.
- The receipt and the supplied handler's database changes use the same SQLAlchemy Session/transaction. If the handler fails, the transaction rolls back and the callback can be retried.
- The mock can send the same callback twice when `/pay` receives `mock_duplicate_callback: true`; default behavior remains one callback.
- P3 component test: `tests/biller_integration/test_topupnet_hard_case.py::test_duplicate_topupnet_success_callback_charges_ledger_once`.
- Concurrent PostgreSQL test: `tests/biller_integration/test_topupnet_hard_case.py::test_concurrent_duplicate_topupnet_callbacks_charge_once`.
- P2 must call this helper from the actual callback endpoint, update Payment state and settle the hold in the same Session, and publish the payment event only when the helper returns `True`. Until that route-level integration exists, this hard case is not fully end-to-end complete.
