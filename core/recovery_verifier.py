
# ==========================================
# JARVIS V7.12.4 - VERIFIED RECOVERY
# ==========================================

import time

from core.system_monitor import is_program_running
from core.system_state import get_system_state


SUPPORTED_PROGRAMS = {
    "spotify": {
        "name": "Spotify",
        "process_names": ["Spotify.exe"]
    }
}

HEALTHY_MEDIA_STATES = {
    "playing",
    "paused"
}


def check_spotify_media():
    """
    Read Spotify playback information.

    Does not start, stop or control Spotify.
    """

    state = get_system_state()

    if not isinstance(state, dict):
        return "unknown"

    playback = state.get("spotify", "unknown")

    if not isinstance(playback, str):
        return "unknown"

    return playback.lower()


def verify_recovery(
    program,
    process_checker=None,
    media_checker=None,
    checks=3,
    interval=2,
    sleep_function=None
):
    """
    Verify application recovery.

    SUCCESS:
        Process stays running and a recognizable
        Spotify media session is detected.

    FAILED:
        Process is confirmed missing.

    UNVERIFIED:
        Process state or functionality cannot
        be fully verified.

    This function does not repair anything.
    """

    if program not in SUPPORTED_PROGRAMS:
        return {
            "status": "UNSUPPORTED",
            "message": "Unsupported application.",
            "checks_completed": 0
        }

    if type(checks) is not int or checks < 2:
        raise ValueError("At least two checks are required.")

    if interval < 0:
        raise ValueError("Interval cannot be negative.")

    if process_checker is None:
        process_checker = is_program_running

    if media_checker is None:
        media_checker = check_spotify_media

    if sleep_function is None:
        sleep_function = time.sleep

    config = SUPPORTED_PROGRAMS[program]

    media_confirmed = False

    for check_number in range(1, checks + 1):

        try:
            running = process_checker(
                config["process_names"]
            )

        except Exception as error:
            return {
                "status": "UNVERIFIED",
                "message": f"Process check unavailable: {error}",
                "checks_completed": check_number
            }

        if running is False:
            return {
                "status": "FAILED",
                "message": (
                    f"{config['name']} is not running."
                ),
                "checks_completed": check_number
            }

        if running is not True:
            return {
                "status": "UNVERIFIED",
                "message": "Process state is unknown.",
                "checks_completed": check_number
            }

        try:
            media_state = media_checker()

            if isinstance(media_state, str):
                media_state = media_state.lower()
            else:
                media_state = "unknown"

            if media_state in HEALTHY_MEDIA_STATES:
                media_confirmed = True

        except Exception as error:
            print(f"[RECOVERY MEDIA CHECK] {error}")

        print(
            f"[RECOVERY] Check {check_number}/{checks}: "
            f"process=RUNNING"
        )

        if check_number < checks:
            sleep_function(interval)

    if not media_confirmed:
        return {
            "status": "UNVERIFIED",
            "message": (
                f"{config['name']} stayed running, "
                "but its media session could not "
                "be confirmed."
            ),
            "checks_completed": checks
        }

    return {
        "status": "SUCCESS",
        "message": (
            f"{config['name']} stayed running "
            "and its media session was detected."
        ),
        "checks_completed": checks
    }


# ==========================================
# STANDALONE TESTS
# ==========================================

def run_tests():

    print("\nJARVIS V7.12.4 - RECOVERY TEST\n")

    no_sleep = lambda seconds: None

    # TEST 1: Healthy program.
    result = verify_recovery(
        "spotify",
        process_checker=lambda names: True,
        media_checker=lambda: "paused",
        checks=3,
        interval=0,
        sleep_function=no_sleep
    )

    assert result["status"] == "SUCCESS"
    print("TEST 1: PASS - Healthy recovery")

    # TEST 2: Process stops during verification.
    states = iter([True, False])

    result = verify_recovery(
        "spotify",
        process_checker=lambda names: next(states),
        media_checker=lambda: "playing",
        checks=3,
        interval=0,
        sleep_function=no_sleep
    )

    assert result["status"] == "FAILED"
    print("TEST 2: PASS - Unstable process detected")

    # TEST 3: Process is running but media unknown.
    result = verify_recovery(
        "spotify",
        process_checker=lambda names: True,
        media_checker=lambda: "unknown",
        checks=3,
        interval=0,
        sleep_function=no_sleep
    )

    assert result["status"] == "UNVERIFIED"
    print("TEST 3: PASS - Unverified functionality")

    # TEST 4: Process cannot be inspected.
    result = verify_recovery(
        "spotify",
        process_checker=lambda names: None,
        media_checker=lambda: "playing",
        checks=3,
        interval=0,
        sleep_function=no_sleep
    )

    assert result["status"] == "UNVERIFIED"
    print("TEST 4: PASS - Unknown process state")

    # TEST 5: Program is unsupported.
    result = verify_recovery(
        "unknown_program",
        checks=3,
        interval=0,
        sleep_function=no_sleep
    )

    assert result["status"] == "UNSUPPORTED"
    print("TEST 5: PASS - Unsupported program blocked")

    # TEST 6: Media is detected later.
    media_states = iter([
        "unknown",
        "unknown",
        "paused"
    ])

    result = verify_recovery(
        "spotify",
        process_checker=lambda names: True,
        media_checker=lambda: next(media_states),
        checks=3,
        interval=0,
        sleep_function=no_sleep
    )

    assert result["status"] == "SUCCESS"
    print("TEST 6: PASS - Delayed media detection")

    print("\nRECOVERY VERIFIER RESULT: 6/6 tests passed")


if __name__ == "__main__":

    import argparse

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--live",
        action="store_true",
        help="Verify actual Spotify recovery"
    )

    args = parser.parse_args()

    run_tests()

    if args.live:
        print("\nREAL SPOTIFY RECOVERY CHECK\n")

        result = verify_recovery("spotify")

        print("\nLIVE RECOVERY RESULT:", result)
