
# ==========================================
# JARVIS V7.7.2 - HISTORY ANSWERS
# ==========================================

from datetime import datetime
from zoneinfo import ZoneInfo

from history.action_logger import get_recent_actions
from history.action_history import (
    get_today_actions,
    format_history_response
)
from history.history_router import detect_history_request


TIMEZONE = ZoneInfo("Europe/Amsterdam")


def make_history_answer(plan):
    """
    Make a factual English answer from the
    stored JARVIS action history.
    """

    query_type = plan.get("query_type")
    action_name = plan.get("action_name")

    if query_type == "none":
        return None

    # Read existing log entries.
    entries = get_recent_actions(10000)

    # Only today's entries for daily questions.
    today_entries = get_today_actions(entries)

    if query_type == "today_summary":
        return format_history_response(today_entries)

    if query_type == "last_action":

        if not entries:
            return "I have no recorded actions yet, sir."

        # The logger appends entries in order.
        last = entries[-1]

        name = last.get("action", "unknown")
        status = last.get("status", "UNVERIFIED")
        timestamp = last.get("timestamp", "")

        try:
            dt = datetime.fromisoformat(
                timestamp.replace("Z", "+00:00")
            ).astimezone(TIMEZONE)

            time_text = dt.strftime("%H:%M")

        except (ValueError, TypeError):
            time_text = "an unknown time"

        return (
            f"Sir, my last recorded action was "
            f"{name} at {time_text}. "
            f"Its status was {status}."
        )

    if query_type == "failed_today":

        failed = [
            entry for entry in today_entries
            if entry.get("status") == "FAILED"
        ]

        if not failed:
            return (
                "I have no failed actions recorded "
                "for today, sir."
            )

        names = [
            str(entry.get("action", "unknown"))
            for entry in failed[-5:]
        ]

        return (
            f"Sir, I have {len(failed)} failed "
            f"actions recorded today. "
            f"The most recent were: "
            + ", ".join(names)
            + "."
        )

    if query_type == "action_check":

        if not action_name:
            return "I could not identify the action, sir."

        matches = [
            entry for entry in today_entries
            if entry.get("action") == action_name
        ]

        if not matches:
            return (
                f"No, sir. I have no record of "
                f"{action_name} today."
            )

        successful = sum(
            1 for entry in matches
            if entry.get("status") == "SUCCESS"
        )

        return (
            f"Sir, I found {len(matches)} recorded "
            f"attempts for {action_name} today. "
            f"{successful} were verified successful."
        )

    return None


def answer_history_question(text):
    """Classify the question and read the real log."""

    plan = detect_history_request(text)

    print("HISTORY PLAN:", plan)

    return make_history_answer(plan)


# ==========================================
# STANDALONE TEST
# ==========================================

if __name__ == "__main__":

    print("\nJARVIS V7.7.2 - HISTORY ASSISTANT")
    print("Type 'stop' to exit.\n")

    while True:

        text = input("You: ").strip()

        if text.lower() == "stop":
            break

        if not text:
            continue

        try:
            answer = answer_history_question(text)

            if answer is None:
                print("Not a history question.\n")
            else:
                print(f"\nJARVIS: {answer}\n")

        except Exception as error:
            print(f"History error: {error}")
