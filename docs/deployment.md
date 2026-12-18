# Deployment and rollback

## Deploy
Every push to `main` that passes the build, lint, tests and the docker job runs the `deploy` job of `.github/workflows/ci.yml` on the self-hosted runner (a team laptop with Docker Desktop):
1. `docker compose up -d --build --wait` rebuilds the images and starts app, db, rabbitmq, notifications, reconciliation, the payment worker, and the three mock billers.
2. The app applies the database migrations when it starts.
3. A health check calls `http://localhost:8000/health`; the job fails if it does not answer.

## Rollback
1. Find the last good commit: the last green run on `main` in the Actions tab (or `git log --oneline`).
2. Actions, then "Rollback", then "Run workflow", and type that commit SHA or tag.
3. The workflow checks out that version, rebuilds and starts it, and runs the same health check.

Manual fallback on the runner laptop:
    git checkout <good-sha>
    docker compose up -d --build --wait
    curl.exe --fail http://localhost:8000/health

## What a rollback does not undo
- Data stays in the `pgdata` volume. A rollback does not undo database migrations. If the bad version added a migration, run `docker compose exec app alembic downgrade -1` before or after redeploying, and check the schema.
- Messages already published to RabbitMQ stay in their queue.

The reconciliation worker consumes `reconciliation.requests`, downloads the requested
settlement CSV, persists the report and items, and applies only safe Unknown/SentToBiller
resolutions when the request has `apply: true`.

## Limits
- The deploy runs on one laptop, which must be on. It is a local deployment as the brief allows; the comparison with cloud options is in the deployment comparison page.
