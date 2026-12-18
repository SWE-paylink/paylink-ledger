# Quality analysis

This document describes the implementation that is currently present in the repository.

## Performance

The project target is 100 payments per second for one minute. This has not been measured
yet. A real load run must record the tool, date, throughput, and p95 latency before the
target can be claimed.

Payment holds lock the paying wallet row, so concurrent payments from different wallets can
run in parallel while payments from one wallet are serialized. Notification delivery and
reconciliation run outside the money-critical request path.

## Availability and failure handling

| Failure | Implemented behavior | Remaining limitation |
|---|---|---|
| Biller timeout | Payment becomes `Unknown` and keeps its hold | Reconciliation is needed for final resolution |
| SMS/push failure | Channels retry independently and persist their results | Retry attempts have no backoff |
| Notification handler exception | RabbitMQ can route the message to `notification.failures` | The failure queue needs operational monitoring |
| Duplicate notification delivery | Unique payment/channel/message key prevents duplicate rows | A concurrent insert race should be exercised on PostgreSQL |
| RabbitMQ unavailable while publishing | The payment remains committed | Without an outbox, the event must be recovered by another process |
| Settlement mismatch | A persisted reconciliation report and item list is created | Support still needs to review amount mismatches and duplicate file rows |

PostgreSQL, RabbitMQ, and the API are still single-instance services in Compose. This is
appropriate for the coursework deployment but is not high availability.

## Modifiability

- A new biller needs an adapter, a factory registration, and worker URL configuration.
- A new notification channel is added to the worker channel map.
- Settlement files use the common reconciliation engine and persistence service.
- Fee and payment-limit changes remain database-backed and do not require a code deploy.

## Evidence still required

- A green GitHub Actions run on the latest commit.
- A real Docker Compose payment through ElectroCo, AquaCo, and TopUpNet.
- A reconciliation request, persisted report, and applied settlement result.
- A measured performance run.
- A successful deployment and rollback run on the self-hosted runner.
