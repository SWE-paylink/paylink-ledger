# PayLink

A university bill-payment and digital-wallet backend built with FastAPI, PostgreSQL, SQLAlchemy, Alembic and RabbitMQ. The API coordinates wallet payments; separate workers process payments, notifications and reconciliation.

## Run locally

Install Docker Desktop and start it. From the repository root run these two commands.

```powershell
docker compose up -d --build --wait
Invoke-RestMethod http://localhost:8000/health
```

Open [API documentation](http://localhost:8000/docs) to explore the endpoints. Stop the stack with `docker compose down`. The PostgreSQL volume persists across ordinary stops.

## System components

| Component | Responsibility |
|---|---|
| Accounts and Ledger | Customer and agent accounts, wallets, top-ups, holds, charges and refunds |
| Catalog | Billers, services, input fields and amount ranges |
| Payments | Payment lifecycle, fraud rules, idempotency and retry processing |
| Biller integration | ElectroCo, AquaCo and TopUpNet adapters and local mock servers |
| Fees | Fee strategies, promotions and agent commissions |
| Notifications and reconciliation | RabbitMQ consumers for notifications and settlement comparison |
| Audit | Records of financial movements and administrative changes |

The API and workers use one PostgreSQL database. Ledger balances are derived from entries. A hold moves money from available to held. A successful charge consumes held funds, while a release returns them to available funds. An uncertain payment retains its hold.

## Tests

For a local Python test environment, install `requirements-dev.txt` and run `python -m pytest -q`. For coverage use `python -m pytest --cov=app --cov-report=term`. PostgreSQL concurrency tests require a dedicated disposable test database via `TEST_DATABASE_URL`. These tests create and drop tables, so never point them at a database containing useful data.

At commit 448b3c1, a local run recorded 276 passed and 12 skipped with no PostgreSQL test URL. Overall app line coverage was 90%. This run does not establish the PostgreSQL concurrency result or the performance target.

## Documentation

- [Requirements](docs/requirements.md) and [design diagrams](docs/design/)
- [Architecture decisions](docs/design/adr/) and [quality analysis](docs/quality-analysis.md)
- [Hard cases](docs/hard-cases.md)
- [Deployment and rollback](docs/deployment.md) and [deployment comparison](docs/deployment-comparison.md)
- [Final report](docs/final-report.pdf) and [demo recording guide](docs/demo-guide.md)
- [Prompt log](docs/prompt-log.md)

## Local deployment

The main-branch deployment is intended for the team's self-hosted runner. Follow the deployment document for health checks and rollback. Confirm the latest workflow run and the recording on the actual runner before submission.
