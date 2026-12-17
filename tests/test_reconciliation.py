from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal

from app.reconciliation.engine import (
    AMOUNT_MISMATCH,
    COMPLETED_NOT_SETTLED,
    DUPLICATE_IN_FILE,
    MATCHED,
    NOT_DUE,
    RESOLVE_COMPLETED,
    RESOLVE_FAILED,
    SETTLED_BUT_NOT_PAID,
    UNKNOWN_TO_PAYLINK,
    SettlementRecord,
    parse_settlement_csv,
    reconcile,
)

FILE_DAY = date(2026, 12, 16)
SENT_ON_THE_DAY = datetime(2026, 12, 16, 10, 0, tzinfo=timezone.utc)
SENT_THE_DAY_AFTER = datetime(2026, 12, 17, 10, 0, tzinfo=timezone.utc)

CSV_TEXT = (
    "paylink_reference,biller_transaction_id,service_id,amount,currency,status,"
    "settled_at\n"
    "REF-1,ECO-1,electricity,350.00,EGP,SETTLED,2026-12-16T10:00:00Z\n"
    "REF-2,ECO-2,electricity,,EGP,REJECTED,2026-12-16T10:05:00Z\n"
)


@dataclass
class FakePayment:
    """Only the fields of the Payment model that the reconciliation reads."""

    reference: str
    status: str
    bill_amount: Decimal = Decimal("350.00")
    created_at: datetime = SENT_ON_THE_DAY


def record(reference, status="SETTLED", amount="350.00"):
    return SettlementRecord(reference, status, Decimal(amount))


def kinds(report):
    return {item.reference: item.kind for item in report.items}


def test_csv_rows_are_read_with_exact_amounts():
    first, second = parse_settlement_csv(CSV_TEXT)
    assert first == SettlementRecord("REF-1", "SETTLED", Decimal("350.00"))
    assert second.status == "REJECTED"
    assert second.amount is None


def test_completed_payment_listed_by_the_biller_matches():
    report = reconcile([FakePayment("REF-1", "Completed")], [record("REF-1")], FILE_DAY)
    assert kinds(report) == {"REF-1": MATCHED}
    assert report.total_matched == 1
    assert report.total_discrepancies == 0


def test_hard_case_7_failed_payment_listed_in_the_file_is_flagged():
    report = reconcile([FakePayment("REF-1", "Failed")], [record("REF-1")], FILE_DAY)
    assert kinds(report) == {"REF-1": SETTLED_BUT_NOT_PAID}
    assert report.total_discrepancies == 1
    assert report.proposed_actions == []


def test_unknown_payment_listed_by_the_biller_is_proposed_as_completed():
    report = reconcile([FakePayment("REF-1", "Unknown")], [record("REF-1")], FILE_DAY)
    assert kinds(report) == {"REF-1": RESOLVE_COMPLETED}
    assert [a.proposed_status for a in report.proposed_actions] == ["Completed"]


def test_unknown_payment_missing_from_the_file_of_its_day_is_proposed_as_failed():
    report = reconcile([FakePayment("REF-1", "Unknown")], [], FILE_DAY)
    assert kinds(report) == {"REF-1": RESOLVE_FAILED}
    assert [a.proposed_status for a in report.proposed_actions] == ["Failed"]


def test_payment_sent_after_the_file_day_is_not_judged_yet():
    payment = FakePayment("REF-1", "Unknown", created_at=SENT_THE_DAY_AFTER)
    report = reconcile([payment], [], FILE_DAY)
    assert kinds(report) == {"REF-1": NOT_DUE}
    assert report.proposed_actions == []


def test_payment_waiting_for_a_callback_is_settled_like_an_unknown_one():
    report = reconcile([FakePayment("REF-1", "SentToBiller")], [], FILE_DAY)
    assert kinds(report) == {"REF-1": RESOLVE_FAILED}


def test_biller_rejection_of_an_unknown_payment_is_proposed_as_failed():
    report = reconcile(
        [FakePayment("REF-1", "Unknown")], [record("REF-1", "REJECTED")], FILE_DAY
    )
    assert kinds(report) == {"REF-1": RESOLVE_FAILED}


def test_record_without_a_payment_is_flagged_and_nothing_is_created():
    report = reconcile([], [record("REF-9")], FILE_DAY)
    assert kinds(report) == {"REF-9": UNKNOWN_TO_PAYLINK}
    assert report.proposed_actions == []


def test_amount_difference_is_flagged():
    report = reconcile(
        [FakePayment("REF-1", "Completed")],
        [record("REF-1", amount="340.00")],
        FILE_DAY,
    )
    assert kinds(report) == {"REF-1": AMOUNT_MISMATCH}


def test_completed_payment_missing_from_the_file_is_flagged():
    report = reconcile([FakePayment("REF-1", "Completed")], [], FILE_DAY)
    assert kinds(report) == {"REF-1": COMPLETED_NOT_SETTLED}


def test_a_reference_listed_twice_is_flagged_once_more():
    report = reconcile(
        [FakePayment("REF-1", "Completed")],
        [record("REF-1"), record("REF-1")],
        FILE_DAY,
    )
    assert sorted(item.kind for item in report.items) == [DUPLICATE_IN_FILE, MATCHED]