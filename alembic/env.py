import os
from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

from app.database import Base
from app.accounts import models as accounts_models  # noqa: F401
from app.audit import models  # noqa: F401
from app.biller_integration import models as biller_integration_models  # noqa: F401
from app.catalog import models as catalog_models  # noqa: F401
from app.fees import models as fees_models  # noqa: F401
from app.ledger import models as ledger_models  # noqa: F401
from app.notifications import models as notification_models  # noqa: F401
from app.payments import models as payment_models  # noqa: F401
from app.reconciliation import models as reconciliation_models  # noqa: F401

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def get_database_url():
    url = os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg://paylink:paylink_dev@localhost:5432/paylink",
    )

    if url.startswith("postgresql://"):
        url = url.replace(
            "postgresql://",
            "postgresql+psycopg://",
            1,
        )

    return url


def run_migrations_offline():
    context.configure(
        url=get_database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    connectable = create_engine(
        get_database_url(),
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
        )

        with context.begin_transaction():
            context.run_migrations()

    connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
