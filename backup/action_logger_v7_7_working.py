
import json
from datetime import datetime, timezone
from pathlib import Path


# ==========================================
# JARVIS V7.7 - ACTION LOGGER
# ==========================================

LOG_FILE = Path(__file__).resolve().parent / "logs" / "jarvis_actions.jsonl"

VALID_STATUSES = {
    "SUCCESS",
    "FAILED",
    "UNVERIFIED"
}

VALID_ACTIONS = {
    "open_spotify",
    "play_music",
    "pause_music",
    "next_track",
    "set_volume",
    "lower_volume",
    "raise_volume"
}


def log_action(name, arguments, status, message=""):
    """
    Registreer een actie in een JSONL-logbestand.

    JSONL betekent: één JSON-object per regel.
    """

    if name not in VALID_ACTIONS:
        raise ValueError(f"Unknown action: {name}")

    if status not in VALID_STATUSES:
        raise ValueError(f"Invalid status: {status}")

    if not isinstance(arguments, dict):
        raise TypeError("Arguments must be a dictionary.")

    if name == "set_volume":
        percent = arguments.get("percent")

        if type(percent) is not int or not 0 <= percent <= 100:
            raise ValueError("Invalid volume percentage.")

        safe_arguments = {"percent": percent}

    else:
        safe_arguments = {}

    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "action": name,
        "arguments": safe_arguments,
        "status": status,
        "message": str(message)[:500]
    }

    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

    with LOG_FILE.open("a", encoding="utf-8") as file:
        file.write(json.dumps(entry, ensure_ascii=False) + "\n")

    return entry


def get_recent_actions(limit=10):
    """Lees de laatste geregistreerde acties."""

    if not LOG_FILE.exists():
        return []

    if not isinstance(limit, int) or limit < 1:
        raise ValueError("Limit must be a positive integer.")

    entries = []

    with LOG_FILE.open("r", encoding="utf-8") as file:
        for line in file:
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue

            if isinstance(entry, dict):
                entries.append(entry)

    return entries[-limit:]


# ==========================================
# STANDALONE TEST
# ==========================================

if __name__ == "__main__":

    print("JARVIS V7.7 - ACTION LOGGER TEST")

    test_cases = [
        (
            "set_volume",
            {"percent": 40},
            "SUCCESS",
            "Volume confirmed at 40 percent."
        ),
        (
            "pause_music",
            {},
            "FAILED",
            "Spotify did not respond."
        ),
        (
            "next_track",
            {},
            "UNVERIFIED",
            "Track change could not be confirmed."
        )
    ]

    for name, arguments, status, message in test_cases:
        log_action(name, arguments, status, message)

    recent = get_recent_actions(3)

    for entry in recent:
        print(
            f"{entry['timestamp']} | "
            f"{entry['action']} | "
            f"{entry['status']}"
        )

    assert len(recent) == 3

    print("\nACTION LOGGER RESULT: 3/3 tests passed")
    print(f"Log file: {LOG_FILE}")
