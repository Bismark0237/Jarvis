
from core.unified_router import (
    detect_direct_command,
    validate_unified_plan
)


tests = [
    ("Open Spotify", "open_spotify"),
    ("Speel muziek af", "play_music"),
    ("Pauzeer Spotify", "pause_music"),
    ("Skip dit nummer", "next_track"),
    ("Volgend nummer", "next_track"),
    ("Volume omhoog", "raise_volume"),
    ("Volume omlaag", "lower_volume"),
    ("Zet volume op 40 procent", "set_volume"),
    ("Jarvis, next track", "next_track"),
    ("Hey Jarvis, pause music", "pause_music")
]


print("\nJARVIS V7.13 - FAST COMMAND TEST\n")

for number, (command, expected) in enumerate(tests, 1):

    plan = detect_direct_command(command)

    assert plan is not None, command

    validated = validate_unified_plan(plan)

    assert validated["intent"] == "action", (
        command, validated
    )

    actual = validated["actions"][0]["name"]

    assert actual == expected, (
        command, actual, expected
    )

    if expected == "set_volume":
        assert (
            validated["actions"][0]["arguments"]["percent"]
            == 40
        )

    print(f"TEST {number}: PASS - {command}")


# Unknown commands should not be forced into an action.
assert detect_direct_command(
    "Wat is de geschiedenis van Spotify?"
) is None

print("TEST 11: PASS - Normal conversation preserved")

assert detect_direct_command(
    "Zet volume op 150 procent"
) is None

print("TEST 12: PASS - Invalid volume rejected")

print("\nFAST COMMAND RESULT: 12/12 tests passed")
