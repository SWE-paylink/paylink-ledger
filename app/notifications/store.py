from sqlalchemy import select

from app.notifications.models import Notification, NotificationAttempt
from app.notifications.retry import DELIVERED
SENT = "sent"
FAILED = "failed"
FAILURE_REASON = "Provider failed after all retries"

def save_notification_results(session, payment_id, message, results):
    for channel, result in results.items():
        existing = session.scalar(
            select(Notification).where(
                Notification.payment_id == payment_id,
                Notification.channel == channel,
                Notification.message == message,
            )
        )
        if existing is not None:
            continue
        delivered = result.status == DELIVERED
        notification = Notification(
            payment_id=payment_id,
            channel=channel,
            message=message,
            status=result.status,
            retry_count=result.attempts - 1,
            failure_reason=None if delivered else FAILURE_REASON,
        )
        session.add(notification)
        session.flush()
        for number in range(1, result.attempts + 1):
            sent = delivered and number == result.attempts
            session.add(
                NotificationAttempt(
                    notification_id=notification.notification_id,
                    attempt_number=number,
                    status=SENT if sent else FAILED,
                )
            )
    session.commit()
