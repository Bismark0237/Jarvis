
# ==========================================
# JARVIS V7.9.7 - DIAGNOSTIC ENGINE
# ==========================================

import json
from datetime import datetime, timezone

from core.crash_detector import check_application_crash
from core.system_monitor import is_program_running


SUPPORTED_APPS = {
    "spotify": {
        "name": "Spotify",
        "executable": "Spotify.exe",
        "process_names": ["Spotify.exe"]
    }
}


def diagnose_application(
    program,
    stopped_at=None,
    crash_checker=None,
    process_checker=None
):
    """
    Perform a read-only application diagnosis.

    No process restarts.
    No file modifications.
    No automatic repairs.
    """

    if program not in SUPPORTED_APPS:
        return {
            "program": program,
            "status": "UNSUPPORTED",
            "findings": ["This application is not configured."],
            "proposed_fix": None
        }

    config = SUPPORTED_APPS[program]

    if crash_checker is None:
        crash_checker = check_application_crash

    if process_checker is None:
        process_checker = is_program_running

    if stopped_at is None:
        stopped_at = datetime.now(timezone.utc)

    findings = []

    # --------------------------------------
    # 1. Check current process state
    # --------------------------------------

    try:
        running = process_checker(
            config["process_names"]
        )

    except Exception as error:
        running = None
        findings.append(
            f"Process check failed: {error}"
        )

    if running is True:
        findings.append(
            f"{config['name']} is currently running."
        )

        return {
            "program": program,
            "status": "RUNNING",
            "running": True,
            "crash_evidence": False,
            "findings": findings,
            "proposed_fix": None
        }

    if running is False:
        findings.append(
            f"{config['executable']} is not running."
        )

    else:
        findings.append(
            "The process state could not be determined."
        )

    # --------------------------------------
    # 2. Check Windows crash evidence
    # --------------------------------------

    try:
        crash_result = crash_checker(
            application=config["executable"],
            stopped_at=stopped_at,
            window_seconds=120
        )

    except Exception as error:
        findings.append(
            f"Crash evidence check failed: {error}"
        )

        return {
            "program": program,
            "status": "DIAGNOSIS_INCOMPLETE",
            "running": running,
            "crash_evidence": None,
            "findings": findings,
            "proposed_fix": None
        }

    crash_detected = (
        crash_result.get("status") == "CRASH_EVIDENCE"
    )

    # --------------------------------------
    # 3. Interpret verified findings
    # --------------------------------------

    if crash_detected:

        event_id = crash_result.get("event_id")
        record_id = crash_result.get("record_id")

        findings.append(
            f"Windows recorded crash evidence: "
            f"Event ID {event_id}, Record {record_id}."
        )

        findings.append(
            "The underlying cause is not yet known."
        )

        status = "CRASH_DETECTED"

        proposed_fix = {
            "action": "RESTART_APPLICATION",
            "application": config["name"],
            "requires_approval": True,
            "description": (
                f"Restart {config['name']} and verify "
                "that the application is running."
            )
        }

    else:

        findings.append(
            "No matching Windows crash event was found."
        )

        findings.append(
            "This does not prove a normal shutdown."
        )

        status = "STOPPED_UNKNOWN_CAUSE"

        proposed_fix = None

    return {
        "program": program,
        "status": status,
        "running": running,
        "crash_evidence": crash_detected,
        "findings": findings,
        "proposed_fix": proposed_fix
    }


def format_diagnosis(report):
    """
    Produce a factual English summary.
    """

    status = report.get("status")

    if status == "RUNNING":
        return (
            "Sir, Spotify is currently running. "
            "No repair is required."
        )

    if status == "CRASH_DETECTED":
        return (
            "Sir, Windows recorded evidence of "
            "a Spotify crash. The exact cause is "
            "not yet known. I recommend restarting "
            "Spotify and checking whether it runs "
            "correctly. Your approval is required."
        )

    if status == "STOPPED_UNKNOWN_CAUSE":
        return (
            "Sir, Spotify is not running, but "
            "I found no matching crash evidence. "
            "It may have been closed normally. "
            "I cannot confirm the cause."
        )

    if status == "DIAGNOSIS_INCOMPLETE":
        return (
            "Sir, I could not complete the diagnosis. "
            "Some system information was unavailable."
        )

    return (
        "Sir, I cannot diagnose this application "
        "with the current configuration."
    )


# ==========================================
# STANDALONE TESTS
# ==========================================

def run_tests():

    print("\nJARVIS V7.9.7 - DIAGNOSTIC TEST\n")

    def fake_crash(**kwargs):
        return {
            "status": "CRASH_EVIDENCE",
            "event_id": 1000,
            "record_id": 123
        }

    def fake_no_crash(**kwargs):
        return {
            "status": "NO_CRASH_EVIDENCE",
            "event_id": None,
            "record_id": None
        }

    # TEST 1: Running normally

    report = diagnose_application(
        "spotify",
        process_checker=lambda names: True,
        crash_checker=fake_no_crash
    )

    assert report["status"] == "RUNNING"
    assert report["proposed_fix"] is None

    print("TEST 1: PASS - Healthy application")

    # TEST 2: Confirmed crash evidence

    report = diagnose_application(
        "spotify",
        process_checker=lambda names: False,
        crash_checker=fake_crash
    )

    assert report["status"] == "CRASH_DETECTED"
    assert report["proposed_fix"]["requires_approval"]

    print("TEST 2: PASS - Crash diagnosis")

    # TEST 3: Normal/unknown stop

    report = diagnose_application(
        "spotify",
        process_checker=lambda names: False,
        crash_checker=fake_no_crash
    )

    assert report["status"] == "STOPPED_UNKNOWN_CAUSE"
    assert report["proposed_fix"] is None

    print("TEST 3: PASS - Unknown cause handled safely")

    # TEST 4: Unsupported application

    report = diagnose_application(
        "unknown_app",
        process_checker=lambda names: False,
        crash_checker=fake_no_crash
    )

    assert report["status"] == "UNSUPPORTED"

    print("TEST 4: PASS - Unsupported app rejected")

    # TEST 5: Diagnostic failure

    def broken_checker(**kwargs):
        raise RuntimeError("Event log unavailable")

    report = diagnose_application(
        "spotify",
        process_checker=lambda names: False,
        crash_checker=broken_checker
    )

    assert report["status"] == "DIAGNOSIS_INCOMPLETE"

    print("TEST 5: PASS - Diagnostic error handled")

    print("\nDIAGNOSTIC ENGINE RESULT: 5/5 tests passed")


if __name__ == "__main__":

    import sys

    run_tests()

    if "--live" in sys.argv:

        print("\nREAL SPOTIFY DIAGNOSIS:\n")

        report = diagnose_application("spotify")

        print(json.dumps(report, indent=2))
        print("\nJARVIS:", format_diagnosis(report))
