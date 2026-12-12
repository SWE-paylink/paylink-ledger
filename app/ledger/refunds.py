import uuid
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.audit.service import AuditService
from app.ledger.models import (
    REFUND_APPROVED,
    REFUND_PENDING,
    REFUND_REJECTED,
    RefundRequest,
    _now,
)
from app.ledger.service import LedgerError, LedgerService, RefundError, to_money


class RefundRequestNotFoundError(LedgerError):
    pass


class InvalidRefundRequestStateError(LedgerError):
    pass


class RefundRequestService:
    """Customer asks, support decides (FR-27). Money moves only when support approves.

    Approving writes the ledger REFUND entry and flips the request to APPROVED in ONE
    transaction, so a crash can never leave "approved but not paid" or "paid but pending".
    """

    def __init__(self, session: Session):
        self.session = session
        self.ledger = LedgerService(session)
        self.audit = AuditService(session)

    def request(
        self, payment_id: uuid.UUID, amount, reason: str, requested_by: str
    ) -> RefundRequest:
        amount = to_money(amount)
        try:
            hold = self.ledger.charged_hold(payment_id, lock=True)  # 404 / only CHARGED; serialises requests
            already = self.ledger.refunded_total(payment_id)
            pending = self._pending_total(payment_id)
            if already + pending + amount > hold.amount:
                raise RefundError(
                    f"Refund exceeds the charge: charged {hold.amount}, already refunded "
                    f"{already}, pending {pending}"
                )
            req = RefundRequest(
                payment_id=payment_id,
                wallet_id=hold.wallet_id,
                amount=amount,
                reason=reason,
                requested_by=requested_by,
            )
            self.session.add(req)
            self.session.flush()
            self._audit("refund.requested", req, requested_by, reason)
            self.session.commit()
            return req
        except Exception:
            self.session.rollback()
            raise

    def approve(self, refund_id: uuid.UUID, decided_by: str) -> RefundRequest:
        try:
            req = self._lock(refund_id)
            if req.status == REFUND_APPROVED:
                self.session.rollback()
                return req  # duplicate click: nothing new is written
            if req.status != REFUND_PENDING:
                raise InvalidRefundRequestStateError(f"Request is already {req.status}")
            self.ledger.refund_in_transaction(
                req.payment_id, req.amount, decided_by, f"Refund request {req.refund_id} approved"
            )
            req.status = REFUND_APPROVED
            req.decided_by = decided_by
            req.decided_at = _now()
            self._audit("refund.approved", req, decided_by, "Approved by support")
            self.session.commit()
            return req
        except Exception:
            self.session.rollback()
            raise

    def reject(self, refund_id: uuid.UUID, decided_by: str, reason: str) -> RefundRequest:
        try:
            req = self._lock(refund_id)
            if req.status == REFUND_REJECTED:
                self.session.rollback()
                return req
            if req.status != REFUND_PENDING:
                raise InvalidRefundRequestStateError(f"Request is already {req.status}")
            req.status = REFUND_REJECTED
            req.decided_by = decided_by
            req.decision_reason = reason
            req.decided_at = _now()
            self._audit("refund.rejected", req, decided_by, reason)
            self.session.commit()
            return req
        except Exception:
            self.session.rollback()
            raise

    def list(self, status: str | None = None) -> list[RefundRequest]:
        stmt = select(RefundRequest).order_by(RefundRequest.created_at, RefundRequest.refund_id)
        if status:
            stmt = stmt.where(RefundRequest.status == status)
        return list(self.session.scalars(stmt))

    # --------------------------------------------------------------- internals
    def _lock(self, refund_id: uuid.UUID) -> RefundRequest:
        stmt = (
            select(RefundRequest)
            .where(RefundRequest.refund_id == refund_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        req = self.session.scalar(stmt)
        if req is None:
            raise RefundRequestNotFoundError(str(refund_id))
        return req

    def _pending_total(self, payment_id: uuid.UUID) -> Decimal:
        total = self.session.scalar(
            select(func.coalesce(func.sum(RefundRequest.amount), 0)).where(
                RefundRequest.payment_id == payment_id, RefundRequest.status == REFUND_PENDING
            )
        )
        return Decimal(str(total)).quantize(Decimal("0.00"))

    def _audit(self, action: str, req: RefundRequest, actor_id: str, reason: str) -> None:
        self.audit.log(
            actor_id=actor_id,
            action=action,
            entity="refund_request",
            entity_id=str(req.refund_id),
            reason=reason,
            metadata={"payment_id": str(req.payment_id), "amount": str(req.amount)},
            commit=False,
        )
