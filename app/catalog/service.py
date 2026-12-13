import os
import uuid
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.audit.service import AuditService
from app.catalog.models import (
    ACTIVE,
    DISABLED,
    Biller,
    BillerService,
    ServiceInputField,
)

# Business rule "5 EGP - 10,000 EGP per payment": configuration, not code.
SYSTEM_MIN_PAYMENT = Decimal(os.getenv("PAYLINK_MIN_PAYMENT", "5"))
SYSTEM_MAX_PAYMENT = Decimal(os.getenv("PAYLINK_MAX_PAYMENT", "10000"))


class CatalogError(Exception):
    pass


class BillerNotFoundError(CatalogError):
    pass


class ServiceNotFoundError(CatalogError):
    pass


class DuplicateNameError(CatalogError):
    pass


class InvalidStateError(CatalogError):
    """The change does not make sense for the current state (e.g. already disabled)."""


class InvalidAmountRangeError(CatalogError):
    """min/max of a service is not a valid range inside the system limits."""


class AmountOutOfRangeError(CatalogError):
    """A payment amount is outside the min/max of its service."""


def _money(value) -> Decimal:
    try:
        return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except InvalidOperation:
        raise InvalidAmountRangeError(f"Not a valid amount: {value!r}") from None


class CatalogService:
    """Billers, their services and the inputs each service needs (FR-6, FR-7).

    Admin changes are audited in the same transaction (FR-25). Billers and services are
    disabled, never deleted, so old payments can still point at them.
    """

    def __init__(self, session: Session):
        self.session = session
        self.audit = AuditService(session)

    # ------------------------------------------------------------ admin: billers
    def create_biller(self, name: str, actor_id: str) -> Biller:
        self._ensure_biller_name_free(name)
        biller = Biller(name=name, status=ACTIVE)
        self.session.add(biller)
        self._save(
            biller, "biller.create", "Biller created", actor_id, {"name": name}, DuplicateNameError
        )
        return biller

    def update_biller(
        self, biller_id: uuid.UUID, actor_id: str, name: str, status: str | None = None
    ) -> Biller:
        biller = self._biller(biller_id)
        if name != biller.name:
            self._ensure_biller_name_free(name)
        before = {"name": biller.name, "status": biller.status}
        biller.name = name
        if status is not None:
            biller.status = status
        self._save(
            biller,
            "biller.update",
            "Biller edited",
            actor_id,
            {"before": before, "after": {"name": biller.name, "status": biller.status}},
            DuplicateNameError,
        )
        return biller

    def disable_biller(self, biller_id: uuid.UUID, actor_id: str, reason: str) -> Biller:
        biller = self._biller(biller_id)
        if biller.status == DISABLED:
            raise InvalidStateError("Biller is already disabled")
        biller.status = DISABLED
        self._save(biller, "biller.disable", reason, actor_id, {"name": biller.name})
        return biller

    # ----------------------------------------------------------- admin: services
    def create_service(
        self,
        biller_id: uuid.UUID,
        name: str,
        min_amount,
        max_amount,
        fields: list[dict],
        actor_id: str,
    ) -> BillerService:
        biller = self._biller(biller_id)
        low, high = _money(min_amount), _money(max_amount)
        self._validate_range(low, high)
        names = [f["field_name"] for f in fields]
        if len(names) != len(set(names)):
            raise DuplicateNameError("Two input fields have the same name")
        self._ensure_service_name_free(biller.biller_id, name)

        service = BillerService(
            biller_id=biller.biller_id, name=name, min_amount=low, max_amount=high, status=ACTIVE
        )
        service.fields = [
            ServiceInputField(
                field_name=f["field_name"],
                field_type=f["field_type"],
                is_required=f.get("is_required", True),
            )
            for f in fields
        ]
        self.session.add(service)
        self._save(
            service,
            "service.create",
            "Service created",
            actor_id,
            {"biller": biller.name, "name": name, "min": str(low), "max": str(high), "fields": names},
            DuplicateNameError,
            entity="biller_service",
        )
        return service

    def update_service(
        self,
        service_id: uuid.UUID,
        actor_id: str,
        name: str | None = None,
        min_amount=None,
        max_amount=None,
    ) -> BillerService:
        service = self._service(service_id)
        before = {
            "name": service.name,
            "min": str(service.min_amount),
            "max": str(service.max_amount),
        }
        low = _money(min_amount) if min_amount is not None else service.min_amount
        high = _money(max_amount) if max_amount is not None else service.max_amount
        self._validate_range(low, high)
        if name is not None and name != service.name:
            self._ensure_service_name_free(service.biller_id, name)
            service.name = name
        service.min_amount, service.max_amount = low, high
        self._save(
            service,
            "service.update",
            "Service edited",
            actor_id,
            {"before": before, "after": {"name": service.name, "min": str(low), "max": str(high)}},
            DuplicateNameError,
            entity="biller_service",
        )
        return service

    def disable_service(self, service_id: uuid.UUID, actor_id: str, reason: str) -> BillerService:
        service = self._service(service_id)
        if service.status == DISABLED:
            raise InvalidStateError("Service is already disabled")
        service.status = DISABLED
        self._save(
            service, "service.disable", reason, actor_id, {"name": service.name},
            entity="biller_service",
        )
        return service

    # ------------------------------------------------------- customer: read only
    def list_billers(self) -> list[Biller]:
        stmt = select(Biller).where(Biller.status == ACTIVE).order_by(Biller.name)
        return list(self.session.scalars(stmt))

    def list_services(self, biller_id: uuid.UUID) -> list[BillerService]:
        biller = self._biller(biller_id)
        if biller.status != ACTIVE:
            raise BillerNotFoundError(str(biller_id))  # hidden from customers
        return [s for s in biller.services if s.status == ACTIVE]

    def get_fields(self, service_id: uuid.UUID) -> list[ServiceInputField]:
        return list(self.get_active_service(service_id).fields)

    # ---------------------------------------------- used by Payment Processing (P2)
    def get_active_service(self, service_id: uuid.UUID) -> BillerService:
        """The service, only if it and its biller are both ACTIVE; else ServiceNotFoundError."""
        service = self.session.get(BillerService, service_id)
        if service is None or service.status != ACTIVE or service.biller.status != ACTIVE:
            raise ServiceNotFoundError(str(service_id))
        return service

    def validate_amount(self, service_id: uuid.UUID, amount) -> BillerService:
        service = self.get_active_service(service_id)
        value = _money(amount)
        if not service.min_amount <= value <= service.max_amount:
            raise AmountOutOfRangeError(
                f"Amount {value} is outside {service.min_amount} - {service.max_amount} EGP"
            )
        return service

    # ----------------------------------------------------------------- internals
    def _biller(self, biller_id: uuid.UUID) -> Biller:
        biller = self.session.get(Biller, biller_id)
        if biller is None:
            raise BillerNotFoundError(str(biller_id))
        return biller

    def _service(self, service_id: uuid.UUID) -> BillerService:
        service = self.session.get(BillerService, service_id)
        if service is None:
            raise ServiceNotFoundError(str(service_id))
        return service

    def _ensure_biller_name_free(self, name: str) -> None:
        if self.session.scalar(select(Biller).where(Biller.name == name)):
            raise DuplicateNameError(f"Biller '{name}' already exists")

    def _ensure_service_name_free(self, biller_id: uuid.UUID, name: str) -> None:
        taken = select(BillerService).where(
            BillerService.biller_id == biller_id, BillerService.name == name
        )
        if self.session.scalar(taken):
            raise DuplicateNameError(f"Service '{name}' already exists for this biller")

    @staticmethod
    def _validate_range(low: Decimal, high: Decimal) -> None:
        if low > high:
            raise InvalidAmountRangeError("min_amount cannot be greater than max_amount")
        if low < SYSTEM_MIN_PAYMENT or high > SYSTEM_MAX_PAYMENT:
            raise InvalidAmountRangeError(
                f"Limits must stay inside {SYSTEM_MIN_PAYMENT} - {SYSTEM_MAX_PAYMENT} EGP"
            )

    def _save(
        self,
        obj,
        action: str,
        reason: str,
        actor_id: str,
        metadata: dict,
        duplicate_error: type[Exception] | None = None,
        entity: str = "biller",
    ) -> None:
        """Flush, write the audit record and commit: change + audit in ONE transaction."""
        try:
            self.session.flush()
            key = obj.biller_id if entity == "biller" else obj.service_id
            self.audit.log(
                actor_id=actor_id, action=action, entity=entity, entity_id=str(key),
                reason=reason, metadata=metadata, commit=False,
            )
            self.session.commit()
        except IntegrityError as exc:  # two admins with the same name at the same moment
            self.session.rollback()
            if duplicate_error is None:
                raise
            raise duplicate_error("Name already exists") from exc
        except Exception:
            self.session.rollback()
            raise
