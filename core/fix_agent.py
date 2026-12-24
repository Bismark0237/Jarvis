
# ==========================================
# JARVIS V7.9.8 - FIX IT AGENT
# ==========================================

import os
import time

from core.system_monitor import is_program_running


SUPPORTED_REPAIRS = {
    "spotify": {
        "name": "Spotify",
        "process_names": ["Spotify.exe"],
        "launch_uri": "spotify:"
    }
}


def repair_application(
    program,
    approved=False,
    launcher=None,
    process_checker=None,
    attempts=10,
    check_interval=1
):
    """
    Attempt a safe application restart.

    Requires explicit user approval.
    Only allowlisted applications are supported.
    """

    if program not in SUPPORTED_REPAIRS:
        return {
            "status": "UNSUPPORTED",
            "message": "Application is not approved for repair."
        }

    if approved is not True:
        return {
            "status": "APPROVAL_REQUIRED",
            "message": "User approval is required."
        }

    config = SUPPORTED_REPAIRS[program]

    if launcher is None:
        launcher = os.startfile

    if process_checker is None:
        process_checker = is_program_running

    try:
        running = process_checker(config["process_names"])

        if running is True:
            return {
                "status": "ALREADY_RUNNING",
                "message": f"{config['name']} is already running."
            }

        if running is None:
            return {
                "status": "UNVERIFIED",
                "message": "Could not determine current process state."
            }

        launcher(config["launch_uri"])

        for _ in range(attempts):

            time.sleep(check_interval)

            running = process_checker(
                config["process_names"]
            )

            if running is True:
                return {
                    "status": "SUCCESS",
                    "message": (
                        f"{config['name']} was launched "
                        "and its process is running."
                    )
                }

            if running is None:
                return {
                    "status": "UNVERIFIED",
                    "message": (
                        "Could not verify the process state."
                    )
                }

        return {
            "status": "UNVERIFIED",
            "message": (
                f"{config['name']} launch was attempted, "
                "but the process was not detected."
            )
        }

    except Exception as error:
        return {
            "status": "FAILED",
            "message": str(error)
        }


# ==========================================
# TESTS
# ==========================================

def run_tests():

    print("\nJARVIS V7.9.8 - FIX AGENT TEST\n")

    launches = []
    state = {"running": False}

    def fake_launcher(uri):
        launches.append(uri)
        state["running"] = True

    def fake_checker(names):
        return state["running"]

    # TEST 1: No permission.
    result = repair_application(
        "spotify",
        approved=False,
        launcher=fake_launcher,
        process_checker=fake_checker,
        check_interval=0
    )

    assert result["status"] == "APPROVAL_REQUIRED"
    assert launches == []

    print("TEST 1: PASS - Approval required")

    # TEST 2: Approved repair.
    result = repair_application(
        "spotify",
        approved=True,
        launcher=fake_launcher,
        process_checker=fake_checker,
        check_interval=0
    )

    assert result["status"] == "SUCCESS"
    assert launches == ["spotify:"]

    print("TEST 2: PASS - Application restarted")

    # TEST 3: Already running.
    result = repair_application(
        "spotify",
        approved=True,
        launcher=fake_launcher,
        process_checker=fake_checker,
        check_interval=0
    )

    assert result["status"] == "ALREADY_RUNNING"
    assert len(launches) == 1

    print("TEST 3: PASS - No unnecessary restart")

    # TEST 4: Unsupported application.
    result = repair_application(
        "unknown_program",
        approved=True,
        launcher=fake_launcher,
        process_checker=fake_checker,
        check_interval=0
    )

    assert result["status"] == "UNSUPPORTED"

    print("TEST 4: PASS - Unknown application blocked")

    # TEST 5: Failed launch.
    state["running"] = False

    def broken_launcher(uri):
        raise OSError("Application cannot be launched.")

    result = repair_application(
        "spotify",
        approved=True,
        launcher=broken_launcher,
        process_checker=fake_checker,
        check_interval=0
    )

    assert result["status"] == "FAILED"

    print("TEST 5: PASS - Launch failure detected")

    print("\nFIX AGENT RESULT: 5/5 tests passed")


if __name__ == "__main__":

    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--live",
        action="store_true",
        help="Test launching the real Spotify application"
    )

    args = parser.parse_args()

    run_tests()

    if args.live:

        print("\nREAL SPOTIFY REPAIR TEST\n")

        approval = input(
            "Allow JARVIS to launch Spotify? (yes/no): "
        ).strip().lower()

        if approval != "yes":
            print("Repair cancelled.")
        else:
            result = repair_application(
                "spotify",
                approved=True
            )

            print("REPAIR RESULT:", result)
