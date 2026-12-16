import csv
from dataclasses import dataclass
from datetime import date, timezone
from decimal import Decimal, InvalidOperation
from io import StringIO

SETTLED = "SETTLED"  # the status the mock billers write for a received payment
COMPLETED = "Completed"
FAILED = "Failed"
PENDING_STATUSES = {"Unknown", "SentToBiller"}

MATCHED = "matched"
AMOUNT_MISMATCH = "amount_mismatch"
COMPLETED_NOT_SETTLED = "completed_not_settled"
SETTLED_BUT_NOT_PAID = "settled_but_not_paid"
UNKNOWN_TO_PAYLINK = "unknown_to_paylink"
DUPLICATE_IN_FILE = "duplicate_in_file"
RESOLVE_COMPLETED = "resolve_completed"
RESOLVE_FAILED = "resolve_failed"
NOT_DUE = "not_due"

DISCREPANCIES = {
    AMOUNT_MISMATCH,
    COMPLETED_NOT_SETTLED,
    SETTLED_BUT_NOT_PAID,
    UNKNOWN_TO_PAYLINK,
    DUPLICATE_IN_FILE,
}


@dataclass(frozen=True)
class SettlementRecord:
    paylink_reference: str
    status: str
    amount: Decimal | None


@dataclass(frozen=True)
class ReconciliationItem:
    reference: str
    kind: str
    payment_status: str | None
    record_status: str | None
    proposed_status: str | None = None
    note: str = ""


@dataclass
class ReconciliationReport:
    items: list[ReconciliationItem]

    @property
    def total_matched(self):
        return sum(1 for item in self.items if item.kind == MATCHED)

    @property
    def total_discrepancies(self):
        return sum(1 for item in self.items if item.kind in DISCREPANCIES)

    @property
    def proposed_actions(self):
        return [item for item in self.items if item.proposed_status]


def parse_settlement_csv(text):
    records = []
    for row in csv.DictReader(StringIO(text)):
        try:
            amount = Decimal(row.get("amount") or "")
        except InvalidOperation:
            amount = None
        records.append(
            SettlementRecord(
                row.get("paylink_reference", ""), row.get("status", ""), amount
            )
        )
    return records


def _sent_on_or_before(payment, file_day: date) -> bool:
    return payment.created_at.astimezone(timezone.utc).date() <= file_day


def _compare(payment, record, file_day):
    settled = record is not None and record.status == SETTLED
    record_status = record.status if record else None

    def item(kind, proposed=None, note=""):
        return ReconciliationItem(
            payment.reference, kind, payment.status, record_status, proposed, note
        )

    if payment.status in PENDING_STATUSES:
        if settled and record.amount == payment.bill_amount:
            return item(RESOLVE_COMPLETED, COMPLETED, "the biller received it")
        if settled:
            return item(AMOUNT_MISMATCH, note="amount differs, needs a review")
        if record is not None:
            return item(RESOLVE_FAILED, FAILED , "the biller rejected it")
        if _sent_on_or_before(payment, file_day):
            return item(RESOLVE_FAILED, FAILED , "not in the file of its day")
        return item(NOT_DUE, note="the file of its day is not here yet")
    if payment.status == COMPLETED:
        if not settled:
            return item(COMPLETED_NOT_SETTLED, note="the biller did not settle it")
        if record.amount != payment.bill_amount:
            return item(AMOUNT_MISMATCH, note="amount differs, needs a review")
        return item(MATCHED)
    if settled:
        return item(SETTLED_BUT_NOT_PAID, note="the biller received it, we did not")
    return item(MATCHED)


def reconcile(payments, records, file_day):
    items = []
    by_reference = {}
    for record in records:
        if record.paylink_reference in by_reference:
            items.append(
                ReconciliationItem(
                    record.paylink_reference,
                    DUPLICATE_IN_FILE,
                    None,
                    record.status,
                    note="listed more than once; the first row is used",
                )
            )
        else:
            by_reference[record.paylink_reference] = record
    known = set()
    for payment in payments:
        known.add(payment.reference)
        items.append(_compare(payment, by_reference.get(payment.reference), file_day))
    for reference, record in by_reference.items():
        if reference not in known:
            items.append(
                ReconciliationItem(
                    reference,
                    UNKNOWN_TO_PAYLINK,
                    None,
                    record.status,
                    note="no payment with this reference",
                )
            )
    return ReconciliationReport(items)