
# ==========================================
# JARVIS V7.12.2 - PROBLEM EVENT BRIDGE
# ==========================================

import tempfile
from pathlib import Path

from core.problem_registry import (
    register_problem,
    get_open_problems,
    get_latest_open_problem
)


SUPPORTED_PROGRAMS = {"spotify"}


def register_confirmed_crash(
    program,
    crash_result,
    db_path=None
):
    """
    Register a verified Windows crash event.

    Does not execute repairs.
    Does not register ordinary program closes.
    """

    if program not in SUPPORTED_PROGRAMS:
        return {
            "created": False,
            "reason": "UNSUPPORTED"
        }

    if not isinstance(crash_result, dict):
        return {
            "created": False,
            "reason": "INVALID_EVIDENCE"
        }

    if crash_result.get("status") != "CRASH_EVIDENCE":
        return {
            "created": False,
            "reason": "NO_CRASH_EVIDENCE"
        }

    record_id = crash_result.get("record_id")

    if type(record_id) is not int or record_id < 1:
        return {
            "created": False,
            "reason": "INVALID_RECORD_ID"
        }

    description = (
        f"Windows crash event for {program}. "
        f"Event ID: {crash_result.get('event_id')}. "
        f"Record ID: {record_id}."
    )

    # Avoid registering the same open crash twice.
    for problem in get_open_problems(db_path):
        if (
            problem["program"] == program
            and problem["problem_type"] == "APPLICATION_CRASH"
            and problem["description"] == description
        ):
            return {
                "created": False,
                "reason": "ALREADY_REGISTERED",
                "problem_id": problem["id"]
            }

    problem_id = register_problem(
        program=program,
        problem_type="APPLICATION_CRASH",
        description=description,
        proposed_fix="RESTART_APPLICATION",
        db_path=db_path
    )

    return {
        "created": True,
        "reason": "REGISTERED",
        "problem_id": problem_id
    }


# ==========================================
# STANDALONE TESTS
# ==========================================

if __name__ == "__main__":

    print("\nJARVIS V7.12.2 - CRASH REGISTRY TEST\n")

    with tempfile.TemporaryDirectory() as folder:

        db = Path(folder) / "test_problems.db"

        evidence = {
            "status": "CRASH_EVIDENCE",
            "event_id": 1000,
            "record_id": 12345
        }

        result = register_confirmed_crash(
            "spotify", evidence, db
        )

        assert result["created"] is True
        print("TEST 1: PASS - Crash registered")

        problem = get_latest_open_problem(db)

        assert problem["program"] == "spotify"
        assert problem["status"] == "OPEN"

        print("TEST 2: PASS - Problem stored correctly")

        duplicate = register_confirmed_crash(
            "spotify", evidence, db
        )

        assert duplicate["created"] is False
        assert duplicate["reason"] == "ALREADY_REGISTERED"

        print("TEST 3: PASS - Duplicate prevented")

        normal_close = register_confirmed_crash(
            "spotify",
            {"status": "NO_CRASH_EVIDENCE"},
            db
        )

        assert normal_close["created"] is False

        print("TEST 4: PASS - Normal close ignored")

        unsupported = register_confirmed_crash(
            "unknown_app", evidence, db
        )

        assert unsupported["created"] is False

        print("TEST 5: PASS - Unsupported app blocked")

        assert len(get_open_problems(db)) == 1

        print("TEST 6: PASS - Database remains consistent")

    print("\nPROBLEM BRIDGE RESULT: 6/6 tests passed")
