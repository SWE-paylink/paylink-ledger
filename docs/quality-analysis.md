# Quality analysis: performance, availability, modifiability

Applies to the architecture in ADR-001 to ADR-003. Numbers marked **TO MEASURE** must be
filled in from a real run before submission.

## Performance (target: 100 payments/s for 1 minute against the mock billers)

* Money steps lock only the paying wallet's row (`SELECT ... FOR UPDATE`), so payments from
  different wallets run in parallel and two payments from one wallet queue up (this is what
  keeps hard case 4 correct).
* A balance is a sum over `ledger_entries` using the index `ix_ledger_wallet_created`
  (wallet, time). Cost grows with the number of entries of that wallet; a cached balance
  snapshot would remove this if needed (not built).
* SMS/push and reconciliation are off the payment path (RabbitMQ), so they add no latency.
* The biller call is the slowest step (ElectroCo < 1 s, AquaCo 2-4 s, 10 s timeout).
* **TO MEASURE:** sustained payments/s and p95 latency from a load run of
  `POST /api/payments`; record the tool, the date and the result here.

## Availability

| Failure | What happens | Evidence |
|---|---|---|
| One biller is down or slow | Only that biller's payments time out (10 s), become Unknown and keep their money held; other billers keep working | one adapter per biller; hard case 2 |
| SMS provider down | The payment still completes; the message is retried 3 times and marked undelivered | hard case 5 tests |
| Notification or reconciliation worker down | Events wait in durable RabbitMQ queues; workers restart automatically (`restart: unless-stopped`) | `docker-compose.yml` |
| Bad deploy | Health check fails, previous images are restored | `scripts/deploy.sh`, `scripts/rollback.sh`, `docs/deployment.md` |
| PostgreSQL, RabbitMQ or the single API instance down | Service stops (single points of failure). Accepted for this project; production would add replicas and managed services | ADR-001, ADR-003 |

## Modifiability

| Change | What has to change |
|---|---|
| New biller | A new adapter, one factory entry and configuration (hard case 8); no other module |
| ElectroCo API v2 | Only the ElectroCo adapter files (`docs/design/electroco-v2-change-report.md`) |
| New biller settlement file | Set `<BILLER>_URL`; the reconciliation module is unchanged |
| New notification channel | Add one channel function to the notification worker's channel list |
| New fee rule or limit | Admin API / configuration tables; no redeploy (FR-24) |
| Move Reconciliation to its own service | Already a separate process; only the database access would need an API |
