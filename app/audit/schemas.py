import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class AuditLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ledger_entry_id: uuid.UUID | None
    actor_id: str
    action: str
    entity: str
    entity_id: str
    reason: str | None
    metadata: dict | None = Field(default=None, validation_alias="extra_data")
    created_at: datetime


class AuditPageResponse(BaseModel):
    items: list[AuditLogResponse]
    total: int
    limit: int
    offset: int


class LedgerCoverageResponse(BaseModel):
    total_entries: int
    audited_entries: int
    percentage: Decimal
    missing_entry_ids: list[uuid.UUID]
