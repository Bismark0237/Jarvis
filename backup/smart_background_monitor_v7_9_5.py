
# ==========================================
# JARVIS V7.9.4 - SMART MONITOR INTEGRATION
# ==========================================

import argparse
import tempfile
import time
from pathlib import Path

from core.smart_monitor import SmartMonitor

from notifications.notification_manager import (
    create_notification,
    get_notifications
)

from notifications.notification_dispatcher import (
    dispatch_notifications
)


CHECK_INTERVAL = 10


def handle_smart_event(event, db_path=None, notifier=None):
    """
    Store and dispatch an alert or recovery notification.
    """

    event_type = event.get("event")
    program = event.get("program", "unknown")
    display_name = event.get("display_name", program)

    if event_type == "EXPECTED_PROCESS_MISSING":
        title = f"JARVIS - {display_name} Not Running"
        message = (
            f"Sir, {display_name} is expected to be running, "
            "but it is no longer detected."
        )
        priority = "HIGH"

    elif event_type == "RECOVERED":
        title = f"JARVIS - {display_name} Recovered"
        message = (
            f"Sir, {display_name} is running again."
        )
        priority = "NORMAL"

    else:
        return {
            "created": False,
            "submitted": False,
            "reason": "IGNORED"
        }

    print(f"[SMART MONITOR] {event_type}: {display_name}")

    result = create_notification(
        event_type=event_type,
        title=title,
        message=message,
        priority=priority,
        dedupe_key=f"{event_type}:{program}",
        cooldown_seconds=0,
        db_path=db_path
    )

    if not result["created"]:
        return {
            "created": False,
            "submitted": False,
            "reason": "DUPLICATE"
        }

    dispatch_result = dispatch_notifications(
        db_path=db_path,
        notifier=notifier
    )

    return {
        "created": True,
        "submitted": dispatch_result["submitted"] > 0,
        "reason": (
            "SUBMITTED"
            if dispatch_result["submitted"] > 0
            else "QUEUED"
        )
    }


def run_live_monitor(interval=CHECK_INTERVAL):
    """
    Monitor Spotify only when explicitly enabled.

    Start Spotify before launching this monitor
    for the first test.
    """

    monitor = SmartMonitor(
        expected_programs={
            "spotify": True
        },
        failure_threshold=2
    )

    print("\nJARVIS V7.9.4 - SMART BACKGROUND MONITOR")
    print("Spotify monitoring: ENABLED")
    print(f"Check interval: {interval} seconds")
    print("Press Ctrl+C to stop.\n")

    try:
        while True:

            events = monitor.check()

            for event in events:
                try:
                    handle_smart_event(event)
                except Exception as error:
                    print(f"[SMART MONITOR ERROR] {error}")

            time.sleep(interval)

    except KeyboardInterrupt:
        print("\n[SMART MONITOR] Stopped by user.")


def run_tests():
    """
    Simulated tests using a temporary database.

    No actual Windows popups.
    """

    print("\nJARVIS V7.9.4 - INTEGRATION TEST\n")

    state = {"spotify": True}

    def fake_provider():
        return {
            "spotify": {
                "display_name": "Spotify",
                "running": state["spotify"]
            }
        }

    monitor = SmartMonitor(
        expected_programs={"spotify": True},
        status_provider=fake_provider,
        failure_threshold=2
    )

    assert monitor.check() == []
    print("TEST 1: PASS - Running program is healthy")

    state["spotify"] = False

    assert monitor.check() == []
    print("TEST 2: PASS - First missing check ignored")

    events = monitor.check()

    assert len(events) == 1
    assert events[0]["event"] == "EXPECTED_PROCESS_MISSING"

    print("TEST 3: PASS - Missing process detected")

    with tempfile.TemporaryDirectory() as folder:

        test_db = Path(folder) / "smart_monitor_test.db"

        sent = []

        def fake_notifier(title, message):
            sent.append((title, message))
            return True

        result = handle_smart_event(
            events[0],
            db_path=test_db,
            notifier=fake_notifier
        )

        assert result["submitted"] is True
        assert len(sent) == 1

        print("TEST 4: PASS - Windows alert dispatched")

        assert monitor.check() == []

        print("TEST 5: PASS - Repeated alert suppressed")

        state["spotify"] = True

        events = monitor.check()

        assert len(events) == 1
        assert events[0]["event"] == "RECOVERED"

        result = handle_smart_event(
            events[0],
            db_path=test_db,
            notifier=fake_notifier
        )

        assert result["submitted"] is True
        assert len(sent) == 2

        print("TEST 6: PASS - Recovery notification")

        saved = get_notifications(
            limit=10,
            db_path=test_db
        )

        assert len(saved) == 2
        assert saved[0]["event_type"] == "RECOVERED"
        assert saved[1]["event_type"] == "EXPECTED_PROCESS_MISSING"

        print("TEST 7: PASS - Both events stored")

    print("\nSMART INTEGRATION RESULT: 7/7 tests passed")


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--watch-spotify",
        action="store_true",
        help="Monitor Spotify continuously"
    )

    parser.add_argument(
        "--interval",
        type=int,
        default=CHECK_INTERVAL
    )

    args = parser.parse_args()

    if args.interval < 2:
        parser.error("Interval must be at least 2 seconds.")

    if args.watch_spotify:
        run_live_monitor(interval=args.interval)
    else:
        run_tests()
