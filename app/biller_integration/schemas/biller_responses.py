"""Response format shared by all biller adapters."""

from dataclasses import dataclass
from enum import Enum


class BillerStatus(str, Enum):
    SUCCESS = "success"
    FAILURE = "failure"
    PENDING = "pending"


@dataclass
class BillerResponse:
    status: BillerStatus
    message: str
    transaction_id: str | None = None
    biller_reference: str | None = None
    paylink_reference: str | None = None

    @property
    def success(self) -> bool:
        """True only when the biller has confirmed success."""
        return self.status == BillerStatus.SUCCESS
