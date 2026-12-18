import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


class ReconciliationRunRequest(BaseModel):
    biller_name: str = Field(min_length=1, max_length=150)
    file_day: date
    settlement_csv: str = Field(min_length=1)
    apply: bool = False


class ReconciliationRequest(BaseModel):
    biller_name: str = Field(min_length=1, max_length=150)
    file_day: date
    settlement_url: str | None = None
    apply: bool = False


class ReconciliationItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    item_id: uuid.UUID
    reference: str
    kind: str
    payment_status: str | None
    record_status: str | None
    proposed_status: str | None
    applied: bool
    note: str


class ReconciliationReportResponse(BaseModel):
    report_id: uuid.UUID
    biller_name: str
    file_day: date
    matched_count: int
    discrepancy_count: int
    applied_count: int
    created_at: datetime
    items: list[ReconciliationItemResponse]
