from dataclasses import dataclass
from decimal import Decimal

MATCHED = "matched"
AMOUNT_MISMATCH = "amount_mismatch"
COMPLETED_NOT_SETTLED = "completed_not_settled"
SETTLED_BUT_NOT_PAID = "settled_but_not_paid"
UNKNOWN_TO_PAYLINK = "unknown_to_paylink"
DUPLICATE_IN_FILE = "duplicate_in_file"
RESOLVE_COMPLETED = "resolve_completed"
RESOLVE_FAILED = "resolve_failed"
NOT_DUE = "not_due"


@dataclass(frozen=True)
class SettlementRecord:
    paylink_reference: str
    status: str
    amount: Decimal | None


def parse_settlement_csv(text):
    raise NotImplementedError


def reconcile(payments, records, file_day):
    raise NotImplementedError