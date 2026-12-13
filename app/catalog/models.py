import uuid
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Numeric,
    String,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

ACTIVE = "ACTIVE"
DISABLED = "DISABLED"
FIELD_TYPES = ("TEXT", "NUMBER", "PHONE")


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Biller(Base):
    """A company that issues bills (ElectroCo, AquaCo, ...). Disabled, never deleted:
    old payments keep pointing at it."""

    __tablename__ = "billers"
    __table_args__ = (CheckConstraint("status IN ('ACTIVE', 'DISABLED')", name="ck_billers_status"),)

    biller_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(150), nullable=False, unique=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default=ACTIVE)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )

    services: Mapped[list["BillerService"]] = relationship(
        back_populates="biller", order_by="BillerService.name"
    )


class BillerService(Base):
    """One thing a biller lets customers pay for (e.g. 'Electricity Bill')."""

    __tablename__ = "biller_services"
    __table_args__ = (
        UniqueConstraint("biller_id", "name", name="uq_biller_services_biller_name"),
        CheckConstraint("status IN ('ACTIVE', 'DISABLED')", name="ck_biller_services_status"),
        CheckConstraint("min_amount > 0", name="ck_biller_services_min_positive"),
        CheckConstraint("max_amount >= min_amount", name="ck_biller_services_range"),
    )

    service_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    biller_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("billers.biller_id"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    min_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    max_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default=ACTIVE)

    biller: Mapped[Biller] = relationship(back_populates="services")
    fields: Mapped[list["ServiceInputField"]] = relationship(
        back_populates="service", order_by="ServiceInputField.field_name", cascade="all, delete-orphan"
    )


class ServiceInputField(Base):
    """An input the customer must give for a service (meter number, phone number, ...)."""

    __tablename__ = "service_input_fields"
    __table_args__ = (
        UniqueConstraint("service_id", "field_name", name="uq_service_input_fields_name"),
        CheckConstraint(
            "field_type IN ('TEXT', 'NUMBER', 'PHONE')", name="ck_service_input_fields_type"
        ),
    )

    field_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    service_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("biller_services.service_id"), nullable=False, index=True
    )
    field_name: Mapped[str] = mapped_column(String(100), nullable=False)
    field_type: Mapped[str] = mapped_column(String(30), nullable=False)
    is_required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    service: Mapped[BillerService] = relationship(back_populates="fields")
