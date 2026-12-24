
# ==========================================
# JARVIS V7.6 - ACTION VERIFIER
# ==========================================

def verify_volume_action(action, before, after):
    """
    Controleert of een volumeactie het
    gewenste Windows-resultaat heeft bereikt.

    Deze functie voert zelf GEEN acties uit.
    """

    name = action.get("name")
    arguments = action.get("arguments", {})

    old_volume = before.get("volume")
    new_volume = after.get("volume")

    # Geen betrouwbare meting beschikbaar
    if (
        type(old_volume) is not int
        or type(new_volume) is not int
    ):
        return {
            "verified": False,
            "message": "Windows volume could not be verified."
        }

    if name == "set_volume":

        target = arguments.get("percent")

        if type(target) is not int or not 0 <= target <= 100:
            return {
                "verified": False,
                "message": "Invalid volume target."
            }

        # Kleine afrondingsverschillen toestaan
        success = abs(new_volume - target) <= 1

        return {
            "verified": success,
            "message": (
                f"Volume confirmed at {new_volume} percent."
                if success
                else (
                    f"Volume verification failed. "
                    f"Expected {target}, measured {new_volume}."
                )
            )
        }

    if name == "lower_volume":

        success = new_volume < old_volume

        return {
            "verified": success,
            "message": (
                f"Volume decreased from {old_volume} "
                f"to {new_volume} percent."
                if success
                else "Volume did not decrease."
            )
        }

    if name == "raise_volume":

        success = new_volume > old_volume

        return {
            "verified": success,
            "message": (
                f"Volume increased from {old_volume} "
                f"to {new_volume} percent."
                if success
                else "Volume did not increase."
            )
        }

    return {
        "verified": False,
        "message": "Action is not supported by this verifier."
    }


# ==========================================
# STANDALONE TESTS - NO WINDOWS ACTIONS
# ==========================================

if __name__ == "__main__":

    tests = [
        {
            "action": {
                "name": "set_volume",
                "arguments": {"percent": 40}
            },
            "before": {"volume": 80},
            "after": {"volume": 40},
            "expected": True
        },
        {
            "action": {
                "name": "lower_volume",
                "arguments": {}
            },
            "before": {"volume": 80},
            "after": {"volume": 65},
            "expected": True
        },
        {
            "action": {
                "name": "raise_volume",
                "arguments": {}
            },
            "before": {"volume": 30},
            "after": {"volume": 45},
            "expected": True
        },
        {
            "action": {
                "name": "set_volume",
                "arguments": {"percent": 40}
            },
            "before": {"volume": 80},
            "after": {"volume": 80},
            "expected": False
        },
        {
            "action": {
                "name": "lower_volume",
                "arguments": {}
            },
            "before": {"volume": 50},
            "after": {"volume": 50},
            "expected": False
        }
    ]

    passed = 0

    for index, test in enumerate(tests, start=1):

        result = verify_volume_action(
            test["action"],
            test["before"],
            test["after"]
        )

        success = result["verified"] == test["expected"]

        if success:
            passed += 1

        print(f"\nTEST {index}: {'PASS' if success else 'FAIL'}")
        print(result["message"])

    print(f"\nRESULT: {passed}/{len(tests)} tests passed")
