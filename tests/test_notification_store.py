from sqlalchemy import select

from app.notifications.models import Notification, NotificationAttempt
from app.notifications.retry import SendResult
from app.notifications.store import save_notification_results


def notifications(session):
    return list(session.scalars(select(Notification).order_by(Notification.channel)))


def attempts(session, notification):
    return list(
        session.scalars(
            select(NotificationAttempt)
            .where(NotificationAttempt.notification_id == notification.notification_id)
            .order_by(NotificationAttempt.attempt_number)
        )
    )




def test_delivered_notification_is_stored_with_one_sent_attempt(session):
    save_notification_results(
        session, "p1", "Your payment was completed.", {"sms": SendResult("delivered", 1)}
    )
    [saved] = notifications(session)
    assert saved.payment_id == "p1"
    assert saved.channel == "sms"
    assert saved.message == "Your payment was completed."
    assert saved.status == "delivered"
    assert saved.retry_count == 0
    assert saved.failure_reason is None
    assert [a.status for a in attempts(session, saved)] == ["sent"]


def test_notification_delivered_after_retries_records_each_attempt(session):
    save_notification_results(
        session, "p1", "text", {"sms": SendResult("delivered", 3)}
    )
    [saved] = notifications(session)
    assert saved.status == "delivered"
    assert saved.retry_count == 2
    assert [a.status for a in attempts(session, saved)] == ["failed", "failed", "sent"]


def test_notification_that_failed_all_retries_is_marked_undelivered(session):
    save_notification_results(
        session, "p1", "text", {"sms": SendResult("undelivered", 4)}
    )
    [saved] = notifications(session)
    assert saved.status == "undelivered"
    assert saved.retry_count == 3
    assert saved.failure_reason
    assert [a.status for a in attempts(session, saved)] == ["failed"] * 4


def test_each_channel_has_its_own_status(session):
    save_notification_results(
        session,
        "p1",
        "text",
        {"sms": SendResult("undelivered", 4), "push": SendResult("delivered", 1)},
    )
    by_channel = {n.channel: n.status for n in notifications(session)}
    assert by_channel == {"push": "delivered", "sms": "undelivered"}


def test_nothing_is_stored_when_there_are_no_results(session):
    save_notification_results(session, "p3", "text", {})
    assert notifications(session) == []


def test_duplicate_event_channel_is_stored_only_once(session):
    results = {"sms": SendResult("delivered", 1)}
    save_notification_results(session, "p4", "completed", results)
    save_notification_results(session, "p4", "completed", results)

    assert len(notifications(session)) == 1
    assert len(attempts(session, notifications(session)[0])) == 1
