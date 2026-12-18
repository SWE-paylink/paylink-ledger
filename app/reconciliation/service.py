"""Application service for persisted settlement reconciliation."""

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.accounts.models import Wallet
from app.catalog.models import Biller, BillerService
from app.events.payment_events import PaymentCompleted, PaymentFailed
from app.events.publisher import publish_event
from app.ledger.models import Hold, HOLD_ACTIVE
from app.ledger.service import LedgerService
from app.payments.models import Payment
from app.payments.service import PaymentError, PaymentService
from app.payments.states import PaymentState
from app.reconciliation.engine import COMPLETED, FAILED, reconcile
from app.reconciliation.models import ReconciliationItemRecord, ReconciliationReport


class ReconciliationError(ValueError):
    """A settlement file cannot be reconciled safely."""


class ReconciliationService:
    def __init__(self, session: Session):
        self.session = session

    def run(
        self,
        biller_name: str,
        file_day: date,
        settlement_csv: str,
        apply: bool = False,
        actor_id: str = "reconciliation",
        broker=None,
    ) -> ReconciliationReport:
        from app.reconciliation.engine import parse_settlement_csv

        biller = self.session.scalar(
            select(Biller).where(Biller.name == biller_name)
        )
        if biller is None:
            raise ReconciliationError(f"Unknown biller: {biller_name}")

        records = parse_settlement_csv(settlement_csv)
        payments = list(
            self.session.scalars(
                select(Payment)
                .join(BillerService, Payment.service_id == BillerService.service_id)
                .where(BillerService.biller_id == biller.biller_id)
            )
        )
        engine_report = reconcile(payments, records, file_day)

        try:
            applied_payments = []
            stored = ReconciliationReport(
                biller_name=biller_name,
                file_day=file_day,
                matched_count=engine_report.total_matched,
                discrepancy_count=engine_report.total_discrepancies,
            )
            self.session.add(stored)
            self.session.flush()

            for item in engine_report.items:
                record = ReconciliationItemRecord(
                    report_id=stored.report_id,
                    reference=item.reference,
                    kind=item.kind,
                    payment_status=item.payment_status,
                    record_status=item.record_status,
                    proposed_status=item.proposed_status,
                    note=item.note,
                )
                self.session.add(record)
                self.session.flush()
                if apply and item.proposed_status in {COMPLETED, FAILED}:
                    applied_payment = self._apply_item(
                        item.reference, item.proposed_status, actor_id
                    )
                    if applied_payment is not None:
                        record.applied = True
                        stored.applied_count += 1
                        applied_payments.append((applied_payment, item.proposed_status, item.note))

            self.session.commit()
            self.session.refresh(stored)
            if broker is not None:
                self._publish_events(applied_payments, broker)
            return stored
        except Exception:
            self.session.rollback()
            raise

    def _apply_item(self, reference: str, target: str, actor_id: str):
        payment = self.session.scalar(
            select(Payment).where(Payment.reference == reference).with_for_update()
        )
        if payment is None:
            return None

        desired = PaymentState.COMPLETED if target == COMPLETED else PaymentState.FAILED
        if PaymentState(payment.status) is desired:
            return None
        if PaymentState(payment.status) not in {
            PaymentState.UNKNOWN,
            PaymentState.SENT_TO_BILLER,
        }:
            return None

        hold = self.session.scalar(
            select(Hold).where(Hold.payment_id == payment.payment_id).with_for_update()
        )
        if hold is None or hold.status != HOLD_ACTIVE:
            raise PaymentError(f"Payment {reference} has no active hold")

        ledger = LedgerService(self.session)
        if desired is PaymentState.COMPLETED:
            ledger.charge_in_transaction(
                hold.hold_id, actor_id, "Settlement reconciliation confirmed"
            )
        else:
            ledger.release_in_transaction(
                hold.hold_id, actor_id, "Settlement reconciliation rejected"
            )
        PaymentService(self.session).transition_payment_in_transaction(
            payment.payment_id, desired, "Settlement reconciliation applied"
        )
        return payment

    def _publish_events(self, applied_payments, broker) -> None:
        for payment, target, note in applied_payments:
            wallet = self.session.get(Wallet, payment.wallet_id)
            customer_id = str(wallet.account.customer_id)
            if target == COMPLETED:
                publish_event(
                    PaymentCompleted(
                        str(payment.payment_id), customer_id, payment.bill_amount,
                        payment.fee_amount, payment.total_amount, payment.updated_at,
                    ),
                    broker,
                )
            else:
                publish_event(
                    PaymentFailed(
                        str(payment.payment_id), customer_id, note, payment.updated_at
                    ),
                    broker,
                )

    def get_report(self, report_id):
        report = self.session.get(ReconciliationReport, report_id)
        if report is None:
            raise ReconciliationError("Reconciliation report not found")
        items = list(
            self.session.scalars(
                select(ReconciliationItemRecord)
                .where(ReconciliationItemRecord.report_id == report_id)
                .order_by(ReconciliationItemRecord.reference, ReconciliationItemRecord.item_id)
            )
        )
        return report, items
