\# Hard cases and their automated tests



Brief section 2.7 requires at least one automated test for each of the 8 hard cases. This table is copied into the final report. Each owner fills in the row of their own case.



| # | Situation | Owner | Test file and test name | Status |

|---|---|---|---|---|

| 1 | Duplicate request, same idempotency key | Person 2 | (owner fills in) | pending |

| 2 | Biller timeout becomes Unknown | Person 2 | (owner fills in) | pending |

| 3 | AquaCo refuses with an error code | Person 3 | (owner fills in) | pending |

| 4 | Two simultaneous payments, balance covers one | Person 1 | `tests/test\_hard\_case\_4\_concurrency.py::test\_two\_simultaneous\_payments\_balance\_covers\_one` | passing in CI |

| 5 | SMS provider down | Person 4 | (owner fills in) | pending |

| 6 | Duplicate TopUpNet callback | Person 3 | (owner fills in) | pending |

| 7 | Settlement file disagrees with PayLink records | Person 4 | (owner fills in) | pending |

| 8 | New biller added, no other module touched | Person 3 | (owner fills in) | pending |



\## Hard case 4 in detail



\- Main test: balance 100.00, two payments of 80.00 released at the same instant by a barrier, repeated for 15 rounds. Exactly one hold succeeds and the other is refused with `InsufficientFundsError` (the Rejected transition). The balance ends at available 20.00 and held 80.00.

\- Related tests in the same file: many wallets in parallel, top-ups mixed with holds, release against charge, simultaneous full refunds, simultaneous refund requests, simultaneous approvals.

\- Every scenario also checks NFR-1 (no negative balance, no double charge) and NFR-5 (100% of ledger entries have an audit record).

\- Earlier basic tests: `tests/test\_ledger\_concurrency.py`.

\- How it is enforced: row locks in PostgreSQL (`SELECT ... FOR UPDATE`), described in `docs/contracts.md`, section "Concurrency rules".

\- Tests need a real PostgreSQL; the CI workflow starts one as a service, so they run on every push.

