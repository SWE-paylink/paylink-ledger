from app.notifications.models import Notification, NotificationAttempt
from app.notifications.retry import DELIVERED


def save_notification_results(session, payment_id, message, results):
    for channel, result in results.items():
        delivered = result.status == DELIVERED
        notification = Notification(
            payment_id=payment_id,
            channel=channel,
            message=message,
            status=result.status,
            retry_count=result.attempts - 1,
            failure_reason=None if delivered else "Provider failed after all retries",
        )
        session.add(notification)
        session.flush()
        for number in range(1, result.attempts + 1):
            sent = delivered and number == result.attempts
            session.add(
                NotificationAttempt(
                    notification_id=notification.notification_id,
                    attempt_number=number,
                    status="sent" if sent else "failed",
                )
            )
    session.commit()