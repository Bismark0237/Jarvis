from actions.application_control import is_app_window_open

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


# ==========================================
# JARVIS V7.6.1 - SPOTIFY VERIFICATION
# ==========================================

def verify_spotify_action(action, before, after):
    """
    Controleer Spotify aan de hand van de
    daadwerkelijk gemeten afspeelstatus.

    Voert zelf geen Windows-acties uit.
    """

    name = action.get("name")

    old_status = before.get("spotify", "unknown")
    new_status = after.get("spotify", "unknown")

    if name == "play_music":
        if new_status == "playing":
            return {
                "verified": True,
                "message": "Spotify is playing."
            }

        return {
            "verified": False,
            "message": (
                "Playback not confirmed. "
                f"Spotify status: {new_status}"
            )
        }

    if name == "pause_music":
        if new_status == "paused":
            return {
                "verified": True,
                "message": "Spotify is paused."
            }

        return {
            "verified": False,
            "message": (
                "Pause not confirmed. "
                f"Spotify status: {new_status}"
            )
        }

    return {
        "verified": False,
        "message": (
            f"Verification not supported for {name}."
        )
    }

# ==========================================
# JARVIS V7.14.2 - APPLICATION VERIFICATION
# ==========================================

def verify_application_action(action):
    """Check whether an application has a visible window."""

    if not isinstance(action, dict):
        return {
            "verified": False,
            "message": "Invalid action."
        }

    applications = {
        "open_edge": "edge",
        "open_chrome": "chrome",
        "open_discord": "discord",
        "open_vscode": "vscode"
    }

    name = action.get("name")

    if name not in applications:
        return {
            "verified": False,
            "message": f"Unsupported application action: {name}"
        }

    app = applications[name]

    try:
        if is_app_window_open(app):
            return {
                "verified": True,
                "message": f"{app} window is open."
            }

        return {
            "verified": False,
            "message": f"{app} window was not detected."
        }

    except Exception as error:
        return {
            "verified": False,
            "message": f"Verification error: {error}"
        }
# ==========================================
# SPOTIFY TESTS
# ==========================================

if __name__ == "__main__":

    spotify_tests = [
        (
            {"name": "play_music"},
            {"spotify": "paused"},
            {"spotify": "playing"},
            True
        ),
        (
            {"name": "pause_music"},
            {"spotify": "playing"},
            {"spotify": "paused"},
            True
        ),
        (
            {"name": "play_music"},
            {"spotify": "paused"},
            {"spotify": "paused"},
            False
        ),
        (
            {"name": "pause_music"},
            {"spotify": "playing"},
            {"spotify": "unknown"},
            False
        )
    ]

    passed = 0

    for index, (action, before, after, expected) in enumerate(
        spotify_tests, start=1
    ):
        result = verify_spotify_action(
            action, before, after
        )

        correct = result["verified"] == expected

        if correct:
            passed += 1

        print(
            f"Spotify test {index}: "
            f"{'PASS' if correct else 'FAIL'}"
        )
        print(result["message"])

    print(
        f"\nSPOTIFY RESULT: "
        f"{passed}/{len(spotify_tests)} tests passed"
    )


# ==========================================
# JARVIS V7.6.2 - NEXT TRACK VERIFICATION
# ==========================================

def verify_next_track(before, after):
    """
    Vergelijk Spotify-trackinformatie vóór en na
    een next_track-opdracht.

    Deze functie voert zelf geen acties uit.
    """

    old_track = before.get("spotify_track")
    new_track = after.get("spotify_track")

    # Zonder twee metingen kunnen we niets bewijzen.
    if not isinstance(old_track, dict) or not isinstance(new_track, dict):
        return {
            "status": "UNVERIFIED",
            "verified": False,
            "message": "Spotify track information is unavailable."
        }

    old_title = str(old_track.get("title") or "").strip()
    old_artist = str(old_track.get("artist") or "").strip()

    new_title = str(new_track.get("title") or "").strip()
    new_artist = str(new_track.get("artist") or "").strip()

    if not old_title or not new_title:
        return {
            "status": "UNVERIFIED",
            "verified": False,
            "message": "Spotify track titles are missing."
        }

    # Titel en artiest vergelijken.
    old_identity = (old_title.casefold(), old_artist.casefold())
    new_identity = (new_title.casefold(), new_artist.casefold())

    if old_identity != new_identity:
        return {
            "status": "SUCCESS",
            "verified": True,
            "message": (
                f"Track changed from '{old_title}' "
                f"to '{new_title}'."
            )
        }

    # Geen verandering waargenomen. Dat hoeft niet
    # te betekenen dat de skip daadwerkelijk mislukte.
    return {
        "status": "UNVERIFIED",
        "verified": False,
        "message": (
            "Spotify still reports the same track. "
            "The skip could not be independently confirmed."
        )
    }


# ==========================================
# NEXT TRACK TESTS
# ==========================================

if __name__ == "__main__":

    tests = [
        {
            "before": {
                "spotify_track": {
                    "title": "Song A",
                    "artist": "Artist A"
                }
            },
            "after": {
                "spotify_track": {
                    "title": "Song B",
                    "artist": "Artist B"
                }
            },
            "expected": "SUCCESS"
        },
        {
            "before": {
                "spotify_track": {
                    "title": "Song A",
                    "artist": "Artist A"
                }
            },
            "after": {
                "spotify_track": {
                    "title": "Song A",
                    "artist": "Artist A"
                }
            },
            "expected": "UNVERIFIED"
        },
        {
            "before": {
                "spotify_track": None
            },
            "after": {
                "spotify_track": {
                    "title": "Song B",
                    "artist": "Artist B"
                }
            },
            "expected": "UNVERIFIED"
        }
    ]

    passed = 0

    for index, test in enumerate(tests, start=1):

        result = verify_next_track(
            test["before"],
            test["after"]
        )

        correct = result["status"] == test["expected"]

        if correct:
            passed += 1

        print(
            f"Track test {index}: "
            f"{'PASS' if correct else 'FAIL'}"
        )
        print(result["message"])

    print(
        f"\nTRACK RESULT: {passed}/{len(tests)} tests passed"
    )
# ==========================================
# JARVIS V7.6.3 - SPOTIFY OPEN VERIFICATION
# ==========================================

def verify_open_spotify(before, after):
    """
    Controleer of de Spotify-app na de opdracht
    daadwerkelijk als Windows-proces draait.
    """

    running_before = before.get("spotify_running")
    running_after = after.get("spotify_running")

    if running_after is True:
        return {
            "status": "SUCCESS",
            "verified": True,
            "message": (
                "Spotify is running."
                if running_before is True
                else "Spotify successfully opened."
            )
        }

    if running_after is False:
        return {
            "status": "UNVERIFIED",
            "verified": False,
            "message": (
                "Spotify.exe was not detected. "
                "The browser version may have opened instead."
            )
        }

    return {
        "status": "UNVERIFIED",
        "verified": False,
        "message": "Spotify process status could not be checked."
    }

# ==========================================
# SPOTIFY OPEN TESTS
# ==========================================

if __name__ == "__main__":

    tests = [
        (
            {"spotify_running": False},
            {"spotify_running": True},
            "SUCCESS"
        ),
        (
            {"spotify_running": True},
            {"spotify_running": True},
            "SUCCESS"
        ),
        (
            {"spotify_running": False},
            {"spotify_running": False},
            "UNVERIFIED"
        ),
        (
            {"spotify_running": False},
            {"spotify_running": None},
            "UNVERIFIED"
        )
    ]

    passed = 0

    for index, (before, after, expected) in enumerate(tests, 1):

        result = verify_open_spotify(before, after)

        correct = result["status"] == expected

        if correct:
            passed += 1

        print(
            f"Spotify open test {index}: "
            f"{'PASS' if correct else 'FAIL'}"
        )
        print(result["message"])

    print(f"\nSPOTIFY OPEN RESULT: {passed}/{len(tests)} tests passed")


