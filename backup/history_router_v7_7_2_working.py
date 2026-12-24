
# ==========================================
# JARVIS V7.7.2 - INTELLIGENT HISTORY ROUTER
# ==========================================

import json
import urllib.request

MODEL = "llama3.2:3b"
OLLAMA_URL = "http://localhost:11434/api/chat"

ALLOWED_QUERIES = {
    "today_summary",
    "last_action",
    "failed_today",
    "action_check",
    "none"
}

ALLOWED_ACTIONS = {
    "open_spotify",
    "play_music",
    "pause_music",
    "next_track",
    "set_volume",
    "lower_volume",
    "raise_volume"
}

SYSTEM_PROMPT = """
You are JARVIS's action-history request classifier.

The user speaks Dutch or English.

Your job is to determine whether the user is asking
about actions JARVIS has previously performed.

You do NOT perform Windows actions.
You do NOT invent action history.
You ONLY classify the user's request.

AVAILABLE QUERY TYPES:

today_summary:
The user asks what JARVIS did today.

last_action:
The user asks about the last recorded action.

failed_today:
The user asks which actions failed today.

action_check:
The user asks whether a specific action was
performed today.

none:
The user is NOT asking about JARVIS's action history.

IMPORTANT:
Questions about the meaning of Spotify or Windows
are NOT history requests.

A request to play music, pause music or change
volume is NOT a history request.

Output ONLY valid JSON.

EXAMPLES:

User: Wat heb je vandaag gedaan?
Output: {"query_type":"today_summary","action_name":null}

User: Wat heb je gedaan vandaag?
Output: {"query_type":"today_summary","action_name":null}

User: Geef een overzicht van je activiteiten vandaag.
Output: {"query_type":"today_summary","action_name":null}

User: Wat was je laatste actie?
Output: {"query_type":"last_action","action_name":null}

User: Is er vandaag iets mislukt?
Output: {"query_type":"failed_today","action_name":null}

User: Welke opdrachten zijn mislukt?
Output: {"query_type":"failed_today","action_name":null}

User: Heb je Spotify vandaag gepauzeerd?
Output: {"query_type":"action_check","action_name":"pause_music"}

User: Heb je vandaag het volume verhoogd?
Output: {"query_type":"action_check","action_name":"raise_volume"}

User: Speel muziek.
Output: {"query_type":"none","action_name":null}

User: Wat vind je van Spotify?
Output: {"query_type":"none","action_name":null}

User: Wat is het volume?
Output: {"query_type":"none","action_name":null}
"""


def detect_history_request(text):

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": text}
    ]

    payload = json.dumps({
        "model": MODEL,
        "messages": messages,
        "format": "json",
        "stream": False,
        "options": {
            "temperature": 0
        }
    }).encode("utf-8")

    request = urllib.request.Request(
        OLLAMA_URL,
        data=payload,
        headers={"Content-Type": "application/json"}
    )

    with urllib.request.urlopen(
        request,
        timeout=120
    ) as response:
        result = json.load(response)

    content = result.get("message", {}).get("content", "")

    try:
        plan = json.loads(content)
    except (json.JSONDecodeError, TypeError):
        return {
            "query_type": "none",
            "action_name": None
        }

    if not isinstance(plan, dict):
        return {
            "query_type": "none",
            "action_name": None
        }

    query_type = plan.get("query_type")
    action_name = plan.get("action_name")

    if query_type not in ALLOWED_QUERIES:
        query_type = "none"

    if query_type == "action_check":
        if action_name not in ALLOWED_ACTIONS:
            query_type = "none"
            action_name = None
    else:
        action_name = None

    return {
        "query_type": query_type,
        "action_name": action_name
    }


# ==========================================
# TEST MODE - NO ACTIONS EXECUTED
# ==========================================

if __name__ == "__main__":

    print("\nJARVIS V7.7.2 - HISTORY ROUTER TEST")
    print("Type 'stop' to exit.\n")

    while True:

        text = input("You: ").strip()

        if text.lower() == "stop":
            break

        if not text:
            continue

        try:
            result = detect_history_request(text)

            print(
                "HISTORY PLAN:",
                json.dumps(
                    result,
                    indent=2,
                    ensure_ascii=False
                )
            )

        except Exception as error:
            print(f"History router error: {error}")
