
# ==========================================
# JARVIS V7.7.1 - ACTION HISTORY ASSISTANT
# ==========================================

from collections import Counter
from datetime import datetime
from zoneinfo import ZoneInfo

from history.action_logger import get_recent_actions


LOCAL_TIMEZONE = ZoneInfo("Europe/Amsterdam")

VALID_STATUSES = {
    "SUCCESS",
    "FAILED",
    "UNVERIFIED"
}


def get_today_actions(entries=None):
    """
    Get actions recorded today in Dutch local time.

    entries can be supplied for testing.
    """

    if entries is None:
        entries = get_recent_actions(10000)

    today = datetime.now(LOCAL_TIMEZONE).date()
    today_actions = []

    for entry in entries:
        if not isinstance(entry, dict):
            continue

        timestamp = entry.get("timestamp")

        if not isinstance(timestamp, str):
            continue

        try:
            action_time = datetime.fromisoformat(
                timestamp.replace("Z", "+00:00")
            )

            # Ignore timestamps without a timezone.
            if action_time.tzinfo is None:
                continue

            local_date = action_time.astimezone(
                LOCAL_TIMEZONE
            ).date()

        except ValueError:
            continue

        if local_date == today:
            today_actions.append(entry)

    return today_actions


def summarize_actions(entries):
    """Create a factual summary of recorded actions."""

    counts = Counter(
        entry.get("status")
        for entry in entries
        if entry.get("status") in VALID_STATUSES
    )

    total = len(entries)

    return {
        "total": total,
        "success": counts["SUCCESS"],
        "failed": counts["FAILED"],
        "unverified": counts["UNVERIFIED"]
    }


def format_history_response(entries):
    """Prepare a factual English response for Jarvis."""

    if not entries:
        return (
            "I have no recorded actions for today, sir."
        )

    summary = summarize_actions(entries)

    response = (
        f"Sir, I have {summary['total']} recorded "
        f"actions today. "
        f"{summary['success']} successful, "
        f"{summary['failed']} failed, and "
        f"{summary['unverified']} unverified."
    )

    if summary["failed"] > 0:
        response += (
            " You can ask me to review "
            "the failed actions."
        )

    return response


def get_today_history_response():
    """Read the actual action log and summarize today."""

    entries = get_today_actions()
    return format_history_response(entries)


# ==========================================
# STANDALONE TESTS
# ==========================================

if __name__ == "__main__":

    print("\nJARVIS V7.7.1 - HISTORY TEST\n")

    # Test with sample data, without changing logs.
    today = datetime.now(LOCAL_TIMEZONE).isoformat()

    test_entries = [
        {
            "timestamp": today,
            "action": "set_volume",
            "status": "SUCCESS"
        },
        {
            "timestamp": today,
            "action": "play_music",
            "status": "SUCCESS"
        },
        {
            "timestamp": today,
            "action": "pause_music",
            "status": "FAILED"
        },
        {
            "timestamp": today,
            "action": "next_track",
            "status": "UNVERIFIED"
        }
    ]

    summary = summarize_actions(
        get_today_actions(test_entries)
    )

    assert summary == {
        "total": 4,
        "success": 2,
        "failed": 1,
        "unverified": 1
    }

    print("TEST 1: PASS - Summary calculations")

    response = format_history_response(test_entries)

    assert "4 recorded actions" in response
    assert "2 successful" in response
    assert "1 failed" in response
    assert "1 unverified" in response

    print("TEST 2: PASS - English summary")

    assert (
        format_history_response([])
        == "I have no recorded actions for today, sir."
    )

    print("TEST 3: PASS - Empty history")

    print("\nREAL ACTION HISTORY:")
    print(get_today_history_response())

    print("\nACTION HISTORY RESULT: 3/3 tests passed")
