import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.audit import schemas
from app.audit.service import AuditService
from app.deps import get_db

router = APIRouter(prefix="/api", tags=["audit"])


@router.get("/audit-logs", response_model=schemas.AuditPageResponse)
def search_audit_logs(
    entity: str | None = None,
    entity_id: str | None = None,
    actor_id: str | None = None,
    action: str | None = None,
    payment_id: uuid.UUID | None = None,
    ledger_entry_id: uuid.UUID | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    if date_from and date_to and date_from > date_to:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "date_from is after date_to")
    page = AuditService(db).search(
        entity=entity, entity_id=entity_id, actor_id=actor_id, action=action,
        payment_id=payment_id, ledger_entry_id=ledger_entry_id,
        date_from=date_from, date_to=date_to, limit=limit, offset=offset,
    )
    return schemas.AuditPageResponse(
        items=page.items, total=page.total, limit=limit, offset=offset
    )


# declared before /audit-logs/{audit_id} so "ledger-coverage" is not read as an id
@router.get("/audit-logs/ledger-coverage", response_model=schemas.LedgerCoverageResponse)
def ledger_coverage(db: Session = Depends(get_db)):
    return AuditService(db).ledger_coverage()


@router.get("/audit-logs/{audit_id}", response_model=schemas.AuditLogResponse)
def get_audit_log(audit_id: int, db: Session = Depends(get_db)):
    record = AuditService(db).get(audit_id)
    if record is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Audit record not found")
    return record
