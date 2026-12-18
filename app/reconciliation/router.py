import json
import os
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.deps import get_db
from app.events.rabbitmq_broker import RabbitMQBroker
from app.reconciliation.schemas import (
    ReconciliationReportResponse,
    ReconciliationRequest,
    ReconciliationRunRequest,
)
from app.reconciliation.service import ReconciliationError, ReconciliationService

router = APIRouter(prefix="/api/reconciliation", tags=["reconciliation"])


def _response(report, items):
    return ReconciliationReportResponse(
        report_id=report.report_id,
        biller_name=report.biller_name,
        file_day=report.file_day,
        matched_count=report.matched_count,
        discrepancy_count=report.discrepancy_count,
        applied_count=report.applied_count,
        created_at=report.created_at,
        items=items,
    )


@router.post("/run", response_model=ReconciliationReportResponse)
def run_reconciliation(
    body: ReconciliationRunRequest, request: Request, db: Session = Depends(get_db)
):
    try:
        report = ReconciliationService(db).run(
            body.biller_name,
            body.file_day,
            body.settlement_csv,
            body.apply,
            broker=getattr(request.app.state, "reconciliation_broker", None),
        )
        _, items = ReconciliationService(db).get_report(report.report_id)
        return _response(report, items)
    except ReconciliationError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc)) from None


@router.post("/request", status_code=status.HTTP_202_ACCEPTED)
def request_reconciliation(body: ReconciliationRequest, request: Request):
    broker = getattr(request.app.state, "reconciliation_broker", None)
    if broker is None:
        url = os.getenv("RABBITMQ_URL")
        if not url:
            raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "RabbitMQ is not configured")
        broker = RabbitMQBroker(url)
    try:
        broker.publish(
            "reconciliation.requests",
            json.dumps(
                {
                    "biller_name": body.biller_name,
                    "file_day": body.file_day.isoformat(),
                    "settlement_url": body.settlement_url,
                    "apply": body.apply,
                }
            ),
        )
    except ConnectionError as exc:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "RabbitMQ is unavailable"
        ) from exc
    return {"queued": True}


@router.get("/reports/{report_id}", response_model=ReconciliationReportResponse)
def get_reconciliation_report(report_id: uuid.UUID, db: Session = Depends(get_db)):
    try:
        report, items = ReconciliationService(db).get_report(report_id)
        return _response(report, items)
    except ReconciliationError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from None
