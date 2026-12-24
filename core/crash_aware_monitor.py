
# ==========================================
# JARVIS V7.9.6 - CRASH-AWARE MONITOR
# ==========================================

import argparse
import tempfile
import time

from datetime import datetime, timezone
from pathlib import Path

from backup.problem_event_bridge_v7_12_2_working import register_confirmed_crash
from core.smart_monitor import SmartMonitor
from core.problem_registry import get_open_problems
from core.crash_detector import check_application_crash
from core.smart_background_monitor import handle_smart_event

CHECK_INTERVAL = 10

PROGRAM_EXE = {
    "spotify": "Spotify.exe"
}


class CrashAwareMonitor:

    def __init__(self, detector=None, notifier=None,
                 db_path=None, status_provider=None):

        self.monitor = SmartMonitor(
            expected_programs={"spotify": True},
            status_provider=status_provider,
            failure_threshold=2
        )

        self.detector = detector or check_application_crash
        self.notifier = notifier
        self.db_path = db_path
        self.problem_db_path = db_path

        self.confirmed_crashes = set()

    def handle_event(self, event):

        event_type = event["event"]
        program = event["program"]

        if event_type == "EXPECTED_PROCESS_MISSING":

            application = PROGRAM_EXE.get(program)

            if not application:
                return "UNKNOWN_PROGRAM"

            print(f"[CRASH CHECK] Checking {application}...")

            stopped_at = datetime.now(timezone.utc)

            # Give Windows time to record the crash.
            # Only used with the real crash detector.
            if self.detector is check_application_crash:
                time.sleep(5)

            try:
                result = self.detector(
                    application=application,
                    stopped_at=stopped_at,
                    window_seconds=120
                )

            except Exception as error:
                print(f"[CRASH CHECK ERROR] {error}")
                return "CHECK_ERROR"

            if result["status"] != "CRASH_EVIDENCE":

                print(
                    f"[MONITOR] {application} stopped, "
                    "but no crash evidence was found. "
                    "No alert sent."
                )

                return "NO_CRASH_EVIDENCE"

            
            # ======================================
            # JARVIS V7.12.2 - PROBLEM MEMORY
            # ======================================

            try:
                registry_result = register_confirmed_crash(
                    program=program,
                    crash_result=result,
                    db_path=self.problem_db_path
                )
                
                if registry_result["created"]:
                    print(
                        "[PROBLEM MEMORY] New problem registered: "
                        f"#{registry_result['problem_id']}"
                    )

                elif registry_result["reason"] == "ALREADY_REGISTERED":
                    print(
                        "[PROBLEM MEMORY] Existing problem: "
                        f"#{registry_result['problem_id']}"
                    )

                else:
                    print(
                        "[PROBLEM MEMORY] Registration skipped: "
                        f"{registry_result['reason']}"
                    )

            except Exception as registry_error:
                print(
                    f"[PROBLEM MEMORY ERROR] {registry_error}"
                )


            notification = handle_smart_event(
                event,
                db_path=self.db_path,
                notifier=self.notifier
            )

            if notification["created"]:
                self.confirmed_crashes.add(program)

            return "CRASH_ALERT"

        if event_type == "RECOVERED":

            if program not in self.confirmed_crashes:
                print(
                    f"[MONITOR] {program} started. "
                    "No recovery alert needed."
                )
                return "NORMAL_START"

            self.confirmed_crashes.remove(program)

            handle_smart_event(
                event,
                db_path=self.db_path,
                notifier=self.notifier
            )

            return "RECOVERY_ALERT"

        return "IGNORED"

    def check(self):

        events = self.monitor.check()

        for event in events:
            self.handle_event(event)

        return events


def run_tests():

    print("\nJARVIS V7.9.6 - CRASH-AWARE TEST\n")

    state = {"spotify": True}

    def fake_status():
        return {
            "spotify": {
                "display_name": "Spotify",
                "running": state["spotify"]
            }
        }

    crash_detected = {"value": False}

    def fake_detector(**kwargs):
        return {
            "status": (
                "CRASH_EVIDENCE"
                if crash_detected["value"]
                else "NO_CRASH_EVIDENCE"
            ),
            "event_id": (
                1000 if crash_detected["value"] else None
            ),
            "record_id": (
                12345 if crash_detected["value"] else None
            )
        }

    with tempfile.TemporaryDirectory() as folder:

        db = Path(folder) / "test.db"
        sent = []

        def fake_notifier(title, message):
            sent.append((title, message))
            return True

        monitor = CrashAwareMonitor(
            detector=fake_detector,
            notifier=fake_notifier,
            db_path=db,
            status_provider=fake_status
        )

        # Normal running state
        assert monitor.check() == []
        print("TEST 1: PASS - Healthy program")

        # Normal close, no crash recorded
        state["spotify"] = False
        monitor.check()
        monitor.check()

        assert len(sent) == 0
        print("TEST 2: PASS - Normal close stays silent")

        # Normal reopen
        state["spotify"] = True
        monitor.check()

        assert len(sent) == 0
        print("TEST 3: PASS - Normal reopen stays silent")

        # Simulated crash
        crash_detected["value"] = True
        state["spotify"] = False

        monitor.check()
        monitor.check()

        assert len(sent) == 1
        print("TEST 4: PASS - Crash creates alert")

        # No duplicate notifications
        monitor.check()

        assert len(sent) == 1
        print("TEST 5: PASS - No repeated crash alert")

        # Recovery after confirmed crash
        state["spotify"] = True
        monitor.check()

        assert len(sent) == 2
        print("TEST 6: PASS - Crash recovery reported")

    print("\nCRASH-AWARE RESULT: 6/6 tests passed")


def run_live():

    monitor = CrashAwareMonitor()

    print("\nJARVIS - CRASH-AWARE MONITOR")
    print("Checking Spotify every 10 seconds.")
    print("Normal closes should remain silent.")
    print("Press Ctrl+C to stop.\n")

    try:
        while True:
            monitor.check()
            time.sleep(CHECK_INTERVAL)

    except KeyboardInterrupt:
        print("\n[MONITOR] Stopped.")


if __name__ == "__main__":

    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()

    if args.live:
        run_live()
    else:
        run_tests()
