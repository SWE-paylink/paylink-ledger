"""Database-backed idempotency guard for TopUpNet terminal callbacks.

Payment Processing (Person 2) calls this after translating the callback with
``TopUpNetAdapter.process_callback``. The supplied handler must update the payment
and settle its ledger hold using the SAME SQLAlchemy Session. The helper commits
both the receipt and handler changes together; an exception rolls the transaction
back so TopUpNet can retry safely.
"""

import hashlib
import json
import uuid
from datetime import datetime, timezone
from typing import Callable

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from app.biller_integration.models import TopUpNetCallbackReceipt
from app.biller_integration.schemas.biller_responses import BillerResponse, BillerStatus


class InvalidTopUpNetCallback(ValueError):
    """The callback is missing the key or is not a terminal result."""


def _payload_hash(response: BillerResponse) -> str:
    canonical = {
        "paylink_reference": response.paylink_reference,
        "transaction_id": response.transaction_id,
        "status": response.status.value,
        "message": response.message,
        "biller_reference": response.biller_reference,
    }
    encoded = json.dumps(canonical, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def process_topupnet_callback_once(
    session: Session,
    response: BillerResponse,
    apply_result: Callable[[BillerResponse], None],
) -> bool:
    """Apply one TopUpNet terminal callback at most once per PayLink payment.

    Returns ``True`` when this is the first callback and ``apply_result`` ran.
    Returns ``False`` for a duplicate; the handler is not called again. The unique
    database constraint makes this safe across concurrent app workers and restarts.

    ``apply_result`` must use ``session`` and must not publish events itself. The
    helper commits only after the handler succeeds. The caller should publish
    PaymentCompleted/PaymentFailed only when this function returns True.
    """

    reference = (response.paylink_reference or "").strip()
    if not reference:
        raise InvalidTopUpNetCallback("paylink_reference is required")
    if response.status not in (BillerStatus.SUCCESS, BillerStatus.FAILURE):
        raise InvalidTopUpNetCallback(
            "TopUpNet callback must have a terminal success or failure status"
        )

    digest = _payload_hash(response)
    values = {
        "receipt_id": uuid.uuid4(),
        "paylink_reference": reference,
        "biller_transaction_id": response.transaction_id,
        "callback_status": response.status.value.upper(),
        "payload_hash": digest,
        "duplicate_count": 0,
        "conflicting_duplicate_count": 0,
        "received_at": datetime.now(timezone.utc),
    }

    # PostgreSQL and SQLite both support INSERT ... ON CONFLICT DO NOTHING.
    # The database UNIQUE key, not a Python lock, arbitrates duplicate delivery
    # across workers and processes. This also avoids SQLite SAVEPOINT edge cases.
    dialect = session.get_bind().dialect.name
    table = TopUpNetCallbackReceipt.__table__
    if dialect == "postgresql":
        statement = pg_insert(table).values(**values).on_conflict_do_nothing(
            index_elements=[table.c.paylink_reference]
        )
    elif dialect == "sqlite":
        statement = sqlite_insert(table).values(**values).on_conflict_do_nothing(
            index_elements=[table.c.paylink_reference]
        )
    else:
        raise RuntimeError(
            f"TopUpNet callback idempotency is not configured for database dialect {dialect!r}"
        )

    try:
        inserted_receipt_id= session.execute(statement.returning(table.c.receipt_id)).scalar_one_or_none()
        inserted = inserted_receipt_id is not None
        if not inserted:
            existing = session.scalar(
                select(TopUpNetCallbackReceipt)
                .where(TopUpNetCallbackReceipt.paylink_reference == reference)
                .with_for_update()
            )
            if existing is None:
                raise RuntimeError(
                    "Callback receipt conflict occurred but the existing receipt was not found"
                )

            existing.duplicate_count += 1
            existing.last_duplicate_at = datetime.now(timezone.utc)
            if existing.payload_hash != digest:
                existing.conflicting_duplicate_count += 1
            session.commit()
            return False

        # Handler and receipt share one transaction/session. If the handler fails,
        # its writes and the new receipt are rolled back so the provider may retry.
        apply_result(response)
        session.commit()
        return True
    except Exception:
        session.rollback()
        raise
