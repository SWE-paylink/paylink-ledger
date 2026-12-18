import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


def _now():
    return datetime.now(timezone.utc)


class Notification(Base):
    """One message to one customer on one channel, with its final status."""

    __tablename__ = "notifications"
    __table_args__ = (
        CheckConstraint(
            "status IN ('delivered', 'undelivered')", name="ck_notifications_status"
        ),
        CheckConstraint("retry_count >= 0", name="ck_notifications_retry_count"),
        UniqueConstraint(
            "payment_id", "channel", "message", name="uq_notifications_event_channel"
        ),
    )

    notification_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    payment_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    channel: Mapped[str] = mapped_column(String(20), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    retry_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    failure_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )


class NotificationAttempt(Base):
    """One try to send a notification."""

    __tablename__ = "notification_attempts"
    __table_args__ = (
        CheckConstraint(
            "status IN ('sent', 'failed')", name="ck_notification_attempts_status"
        ),
        UniqueConstraint(
            "notification_id", "attempt_number", name="uq_notification_attempts_number"
        ),
    )

    attempt_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    notification_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("notifications.notification_id"), nullable=False, index=True
    )
    attempt_number: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    error_message: Mapped[str | None] = mapped_column(String(255), nullable=True)
    attempted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )
