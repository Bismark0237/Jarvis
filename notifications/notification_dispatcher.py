
# ==========================================
# JARVIS V7.8.3 - NOTIFICATION DISPATCHER
# ==========================================

import tempfile
import sys
from pathlib import Path

from notifications.notification_manager import (
    create_notification,
    get_pending_notifications,
    mark_delivered
)

from notifications.windows_notifications import show_windows_notification


def dispatch_notifications(
    db_path=None,
    notifier=None,
    limit=20
):
    """
    Submit pending notifications to Windows.

    A notification is marked as delivered when
    Windows accepts the submission request.

    Actual visibility is not guaranteed.
    """

    if notifier is None:
        notifier = show_windows_notification

    pending = get_pending_notifications(db_path)

    submitted = 0
    failed = 0

    for notification in pending[:limit]:

        notification_id = notification["id"]

        try:
            success = notifier(
                notification["title"],
                notification["message"]
            )

            if success:
                if mark_delivered(
                    notification_id,
                    db_path
                ):
                    submitted += 1
                    print(
                        f"[DISPATCH] Submitted #{notification_id}"
                    )
                else:
                    failed += 1
            else:
                failed += 1
                print(
                    f"[DISPATCH] Failed #{notification_id}"
                )

        except Exception as error:
            failed += 1
            print(
                f"[DISPATCH ERROR] "
                f"#{notification_id}: {error}"
            )

    return {
        "submitted": submitted,
        "failed": failed
    }


# ==========================================
# STANDALONE TESTS
# ==========================================

if __name__ == "__main__":

    print("\nJARVIS V7.8.3 - DISPATCHER TEST\n")

    # Use a temporary database.
    # Your actual notification database is untouched.

    with tempfile.TemporaryDirectory() as folder:

        test_db = Path(folder) / "test.db"

        created = create_notification(
            event_type="TEST",
            title="JARVIS Test",
            message="Testing notification delivery.",
            priority="NORMAL",
            db_path=test_db
        )

        assert created["created"]
        print("TEST 1: PASS - Notification queued")

        # Fake Windows delivery for safe testing.
        result = dispatch_notifications(
            db_path=test_db,
            notifier=lambda title, message: True
        )

        assert result == {
            "submitted": 1,
            "failed": 0
        }

        assert get_pending_notifications(test_db) == []

        print("TEST 2: PASS - Successful submission")

        # Already submitted: should not send again.
        result = dispatch_notifications(
            db_path=test_db,
            notifier=lambda title, message: True
        )

        assert result["submitted"] == 0

        print("TEST 3: PASS - No duplicate submission")

        # Test failure handling.
        create_notification(
            event_type="TEST_FAILURE",
            title="Failure test",
            message="This should remain pending.",
            priority="HIGH",
            db_path=test_db
        )

        result = dispatch_notifications(
            db_path=test_db,
            notifier=lambda title, message: False
        )

        assert result["failed"] == 1
        assert len(get_pending_notifications(test_db)) == 1

        print("TEST 4: PASS - Failed delivery stays pending")

    print("\nNOTIFICATION DISPATCHER RESULT: 4/4 tests passed")

    # Optional real Windows popup.
    if "--popup" in sys.argv:

        print("\nTesting real Windows notification...\n")

        with tempfile.TemporaryDirectory() as folder:

            test_db = Path(folder) / "popup_test.db"

            create_notification(
                event_type="SYSTEM_TEST",
                title="JARVIS - Notification System",
                message=(
                    "Sir, your notification dispatcher "
                    "is operational."
                ),
                priority="NORMAL",
                db_path=test_db
            )

            result = dispatch_notifications(db_path=test_db)

            print("REAL WINDOWS RESULT:", result)

