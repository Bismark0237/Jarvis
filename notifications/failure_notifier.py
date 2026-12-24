
# ==========================================
# JARVIS V7.8.4 - AUTOMATIC FAILURE NOTIFIER
# ==========================================

from notifications.notification_manager import create_notification
from notifications.notification_dispatcher import dispatch_notifications


def notify_action_failure(action_name, status, message=""):
    """
    Automatically notify the user when an action fails.

    SUCCESS and UNVERIFIED do not trigger
    failure notifications.
    """

    if status != "FAILED":
        return {
            "notified": False,
            "reason": "NOT_FAILED"
        }

    if not isinstance(action_name, str) or not action_name.strip():
        return {
            "notified": False,
            "reason": "INVALID_ACTION"
        }

    action_name = action_name.strip()

    title = "JARVIS - Action Failed"

    notification_message = (
        f"Sir, the action '{action_name}' failed."
    )

    if message:
        notification_message += f" {str(message)[:250]}"

    try:
        result = create_notification(
            event_type="ACTION_FAILED",
            title=title,
            message=notification_message,
            priority="HIGH",
            dedupe_key=f"action_failed:{action_name}",
            cooldown_seconds=300
        )

        if not result["created"]:
            print(
                f"[NOTIFIER] Duplicate suppressed: {action_name}"
            )

            return {
                "notified": False,
                "reason": "DUPLICATE"
            }

        print(
            f"[NOTIFIER] Failure notification queued: {action_name}"
        )

        dispatch_result = dispatch_notifications()

        return {
            "notified": dispatch_result["submitted"] > 0,
            "reason": (
                "SUBMITTED"
                if dispatch_result["submitted"] > 0
                else "QUEUED"
            )
        }

    except Exception as error:
        print(f"[NOTIFIER ERROR] {error}")

        return {
            "notified": False,
            "reason": "ERROR"
        }


# ==========================================
# STANDALONE TEST - NO REAL FAILURE REQUIRED
# ==========================================

if __name__ == "__main__":

    print("\nJARVIS V7.8.4 - FAILURE NOTIFIER TEST\n")

    result = notify_action_failure(
        action_name="pause_music",
        status="FAILED",
        message="Spotify did not respond."
    )

    print("TEST RESULT:", result)

    if result["reason"] in {"SUBMITTED", "QUEUED"}:
        print("TEST 1: PASS - Failure notification created")
    elif result["reason"] == "DUPLICATE":
        print("TEST 1: SKIPPED - Duplicate suppressed")
    else:
        print("TEST 1: FAILED")

    success_result = notify_action_failure(
        action_name="play_music",
        status="SUCCESS"
    )

    assert success_result["reason"] == "NOT_FAILED"

    print("TEST 2: PASS - Successful actions ignored")

    unverified_result = notify_action_failure(
        action_name="next_track",
        status="UNVERIFIED"
    )

    assert unverified_result["reason"] == "NOT_FAILED"

    print("TEST 3: PASS - Unverified actions ignored")

    print("\nFAILURE NOTIFIER TEST COMPLETE")
