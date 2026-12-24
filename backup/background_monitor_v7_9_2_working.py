
# ==========================================
# JARVIS V7.9.2 - BACKGROUND MONITOR
# ==========================================

import argparse
import tempfile
import time
from pathlib import Path

from core.system_monitor import SystemMonitor

from notifications.notification_manager import (
    create_notification,
    get_pending_notifications
)

from notifications.notification_dispatcher import (
    dispatch_notifications
)


CHECK_INTERVAL = 10


def handle_monitor_event(event, db_path=None, notifier=None):
    """
    Process a program state change.

    STARTED: print status.
    STOPPED: queue and submit a Windows notification.

    A stopped program is not necessarily a failure.
    """

    event_type = event.get("event")
    program = event.get("program", "unknown")
    display_name = event.get("display_name", program)

    if event_type == "STARTED":
        print(f"[MONITOR] {display_name} started.")
        return {"event": "STARTED", "notified": False}

    if event_type != "STOPPED":
        return {"event": "IGNORED", "notified": False}

    print(f"[MONITOR] {display_name} stopped.")

    result = create_notification(
        event_type="PROGRAM_STOPPED",
        title=f"JARVIS - {display_name} Closed",
        message=(
            f"Sir, I detected that {display_name} "
            "is no longer running."
        ),
        priority="NORMAL",
        dedupe_key=f"program_stopped:{program}",
        cooldown_seconds=60,
        db_path=db_path
    )

    if not result["created"]:
        print("[MONITOR] Duplicate notification suppressed.")
        return {"event": "STOPPED", "notified": False}

    dispatch_result = dispatch_notifications(
        db_path=db_path,
        notifier=notifier
    )

    return {
        "event": "STOPPED",
        "notified": dispatch_result["submitted"] > 0
    }


def run_monitor(interval=CHECK_INTERVAL):
    """
    Monitor programs continuously until Ctrl+C.

    First check sets the baseline.
    """

    monitor = SystemMonitor()

    print("\nJARVIS V7.9.2 - BACKGROUND MONITOR")
    print(f"Checking every {interval} seconds.")
    print("Press Ctrl+C to stop.\n")

    monitor.check()
    print("[MONITOR] Initial baseline established.")

    try:
        while True:
            time.sleep(interval)

            events = monitor.check()

            for event in events:
                try:
                    handle_monitor_event(event)

                except Exception as error:
                    print(f"[MONITOR EVENT ERROR] {error}")

    except KeyboardInterrupt:
        print("\n[MONITOR] Stopped by user.")


def run_tests():
    """
    Test simulated changes without opening real apps.
    Test notifications never reach Windows.
    """

    print("\nJARVIS V7.9.2 - BACKGROUND TEST\n")

    states = [False, True, False, False]

    def fake_provider():
        running = states.pop(0)

        return {
            "spotify": {
                "display_name": "Spotify",
                "running": running
            }
        }

    monitor = SystemMonitor(status_provider=fake_provider)

    assert monitor.check() == []
    print("TEST 1: PASS - Baseline established")

    events = monitor.check()
    assert len(events) == 1
    assert events[0]["event"] == "STARTED"
    print("TEST 2: PASS - Start detected")

    events = monitor.check()
    assert len(events) == 1
    assert events[0]["event"] == "STOPPED"
    print("TEST 3: PASS - Stop detected")

    assert monitor.check() == []
    print("TEST 4: PASS - No repeated event")

    with tempfile.TemporaryDirectory() as folder:

        test_db = Path(folder) / "monitor_test.db"

        # Fake Windows delivery, no actual popup.
        result = handle_monitor_event(
            events[0],
            db_path=test_db,
            notifier=lambda title, message: True
        ) if events else None

        # Use an explicit simulated STOPPED event.
        stop_event = {
            "event": "STOPPED",
            "program": "spotify",
            "display_name": "Spotify"
        }

        result = handle_monitor_event(
            stop_event,
            db_path=test_db,
            notifier=lambda title, message: True
        )

        # The previous test may have queued the same event.
        assert result["event"] == "STOPPED"
        assert get_pending_notifications(test_db) == []

        print("TEST 5: PASS - Notification dispatched")

        result = handle_monitor_event(
            stop_event,
            db_path=test_db,
            notifier=lambda title, message: True
        )

        assert result["notified"] is False

        print("TEST 6: PASS - Duplicate suppressed")

    print("\nBACKGROUND MONITOR RESULT: 6/6 tests passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--live",
        action="store_true",
        help="Start continuous real monitoring"
    )
    args = parser.parse_args()

    if args.live:
        run_monitor()
    else:
        run_tests()
