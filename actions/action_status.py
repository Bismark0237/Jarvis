
# ==========================================
# JARVIS V7.6.4 - ACTION STATUS MANAGER
# ==========================================

def determine_action_status(execution_success, verification):
    """
    Classify an action result.

    SUCCESS: independently verified.
    FAILED: execution failed or failure was confirmed.
    UNVERIFIED: execution reported success, but the
                desired result was not confirmed.
    """

    if not execution_success:
        return {
            "status": "FAILED",
            "message": "The action could not be executed."
        }

    if not isinstance(verification, dict):
        return {
            "status": "UNVERIFIED",
            "message": "No verification result is available."
        }

    if verification.get("verified") is True:
        return {
            "status": "SUCCESS",
            "message": verification.get(
                "message",
                "Action completed and verified."
            )
        }

    if verification.get("status") == "FAILED":
        return {
            "status": "FAILED",
            "message": verification.get(
                "message",
                "The action failed verification."
            )
        }

    return {
        "status": "UNVERIFIED",
        "message": verification.get(
            "message",
            "The action could not be independently verified."
        )
    }


# ==========================================
# STANDALONE TESTS
# ==========================================

if __name__ == "__main__":

    tests = [
        (True, {"verified": True}, "SUCCESS"),
        (False, {"verified": False}, "FAILED"),
        (True, {"verified": False}, "UNVERIFIED"),
        (True, None, "UNVERIFIED"),
        (
            True,
            {"verified": False, "status": "FAILED"},
            "FAILED"
        ),
    ]

    passed = 0

    for index, (executed, verification, expected) in enumerate(
        tests, start=1
    ):

        result = determine_action_status(
            executed,
            verification
        )

        correct = result["status"] == expected

        if correct:
            passed += 1

        print(
            f"Test {index}: "
            f"{'PASS' if correct else 'FAIL'}"
        )
        print("Status:", result["status"])

    print(
        f"\nACTION STATUS RESULT: "
        f"{passed}/{len(tests)} tests passed"
    )
