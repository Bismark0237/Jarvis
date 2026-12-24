
# ==========================================
# JARVIS V7.12.5 - VERIFIED FIX
# ==========================================

from core.recovery_verifier import verify_recovery


REPAIR_SUCCESS_STATES = {
    "SUCCESS",
    "ALREADY_RUNNING"
}


def verify_fix_result(
    program,
    repair_result,
    verifier=None
):
    """
    Evaluate an approved repair and recovery result.

    Does not run repairs.
    Does not modify the problem database.
    """

    if not isinstance(repair_result, dict):
        return {
            "status": "UNVERIFIED",
            "resolved": False,
            "message": "Repair result is unavailable."
        }

    repair_status = repair_result.get("status")

    if repair_status not in REPAIR_SUCCESS_STATES:
        return {
            "status": "FAILED",
            "resolved": False,
            "message": (
                "The repair did not report a successful "
                "restart."
            )
        }

    if verifier is None:
        verifier = verify_recovery

    try:
        recovery_result = verifier(program)
    except Exception as error:
        return {
            "status": "UNVERIFIED",
            "resolved": False,
            "message": (
                f"Recovery verification failed: {error}"
            )
        }

    if not isinstance(recovery_result, dict):
        return {
            "status": "UNVERIFIED",
            "resolved": False,
            "message": "Invalid recovery verification result."
        }

    status = recovery_result.get("status")

    if status == "SUCCESS":
        return {
            "status": "SUCCESS",
            "resolved": True,
            "message": (
                "The application recovery was verified."
            )
        }

    if status == "FAILED":
        return {
            "status": "FAILED",
            "resolved": False,
            "message": (
                "The application failed its recovery check."
            )
        }

    return {
        "status": "UNVERIFIED",
        "resolved": False,
        "message": (
            "The application restarted, but recovery "
            "could not be fully verified."
        )
    }


# ==========================================
# STANDALONE TESTS
# ==========================================

def run_tests():

    print("\nJARVIS V7.12.5 - VERIFIED FIX TEST\n")

    successful_repair = {"status": "SUCCESS"}

    # Test 1
    result = verify_fix_result(
        "spotify",
        successful_repair,
        verifier=lambda program: {"status": "SUCCESS"}
    )

    assert result["resolved"] is True
    print("TEST 1: PASS - Verified recovery")

    # Test 2
    result = verify_fix_result(
        "spotify",
        successful_repair,
        verifier=lambda program: {"status": "UNVERIFIED"}
    )

    assert result["resolved"] is False
    assert result["status"] == "UNVERIFIED"
    print("TEST 2: PASS - Unverified stays open")

    # Test 3
    result = verify_fix_result(
        "spotify",
        successful_repair,
        verifier=lambda program: {"status": "FAILED"}
    )

    assert result["resolved"] is False
    assert result["status"] == "FAILED"
    print("TEST 3: PASS - Failed recovery stays open")

    # Test 4
    result = verify_fix_result(
        "spotify",
        {"status": "FAILED"},
        verifier=lambda program: {"status": "SUCCESS"}
    )

    assert result["resolved"] is False
    print("TEST 4: PASS - Failed repair cannot pass")

    # Test 5
    result = verify_fix_result(
        "spotify",
        {"status": "ALREADY_RUNNING"},
        verifier=lambda program: {"status": "SUCCESS"}
    )

    assert result["resolved"] is True
    print("TEST 5: PASS - Already running verified")

    # Test 6
    def broken_verifier(program):
        raise RuntimeError("Verification unavailable")

    result = verify_fix_result(
        "spotify",
        successful_repair,
        verifier=broken_verifier
    )

    assert result["resolved"] is False
    assert result["status"] == "UNVERIFIED"

    print("TEST 6: PASS - Verification errors handled")

    # Test 7
    result = verify_fix_result(
        "spotify",
        None
    )

    assert result["resolved"] is False
    print("TEST 7: PASS - Missing result handled")

    print("\nVERIFIED FIX RESULT: 7/7 tests passed")


if __name__ == "__main__":
    run_tests()
