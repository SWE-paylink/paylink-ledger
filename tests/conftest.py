import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.accounts import models  # noqa: F401
from app.audit import models as audit_models  # noqa: F401
from app.biller_integration import models as biller_integration_models  # noqa: F401
from app.catalog import models as catalog_models  # noqa: F401
from app.database import Base
from app.deps import get_db
from app.fees import models as fees_models  # noqa: F401
from app.ledger import models as ledger_models  # noqa: F401
from app.main import app
from app.notifications import models as notification_models  # noqa: F401
from app.payments import models as payment_models  # noqa: F401
from app.reconciliation import models as reconciliation_models  # noqa: F401


@pytest.fixture
def session():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    db = sessionmaker(bind=engine, autoflush=False)()
    yield db
    db.close()


@pytest.fixture
def client(session):
    app.dependency_overrides[get_db] = lambda: session
    yield TestClient(app)
    app.dependency_overrides.clear()


# Real PostgreSQL is used only by concurrency tests when TEST_DATABASE_URL is set.
@pytest.fixture
def pg_session_factory():
    url = os.getenv("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL not set: needs a real PostgreSQL")
    engine = create_engine(url, pool_size=20)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield sessionmaker(bind=engine, autoflush=False)
    Base.metadata.drop_all(engine)
    engine.dispose()
