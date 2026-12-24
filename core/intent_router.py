
import json
import urllib.request

from core.system_state import get_system_state


# ==========================================
# JARVIS V7.3 - INTELLIGENT INTENT ROUTER
# ==========================================

MODEL = "llama3.2:3b"
OLLAMA_URL = "http://localhost:11434/api/chat"

ALLOWED_TOOLS = {
    "open_spotify",
    "play_music",
    "pause_music",
    "next_track",
    "set_volume",
    "lower_volume",
    "raise_volume",
    "open_edge",
    "open_chrome",
    "open_discord",
    "open_vscode",
}


# ==========================================
# AI SYSTEM PROMPT
# ==========================================

SYSTEM_PROMPT = """
You are JARVIS, an intelligent Windows assistant action planner.

Your task is to understand the user's actual intent and
produce a structured JSON action plan.

The user speaks Dutch or English.

CLASSIFICATION:

ACTION:
Choose "action" when the user asks to perform an operation
or clearly requests a change to the computer's current state.

CHAT:
Choose "chat" for information requests, explanations,
opinions, or ordinary conversation.

CLARIFY:
Choose "clarify" when the user's intended action is unclear.

AVAILABLE ACTIONS:

open_spotify:
Open the Spotify application.

play_music:
Start or resume Spotify music playback.
Do not confuse playing music with skipping songs.

pause_music:
Pause Spotify music playback.
Do not use play_music when asked to pause.

next_track:
Skip the current song and play the next track.
Do not skip merely because the user mentions a song.

set_volume:
Set Windows volume to an explicitly requested percentage.
Requires {"percent": integer} between 0 and 100.

lower_volume:
Decrease Windows volume.

raise_volume:
Increase Windows volume.

CONTEXT RULES:


Use the CURRENT COMPUTER STATE to resolve references
like "it", "that", "zachter", and "harder".

Do not assume the user performed an action
unless the computer state confirms it.

If Spotify is playing and the user complains
that something is too loud, assume they mean
the current audio volume.

Examples:
"Dat staat veel te hard"
"Dit is echt te luid"
"De muziek staat te hard"
"That's way too loud"

These are clear requests to lower the volume,
not ambiguous statements.

Choose lower_volume.

Do NOT choose clarify for these situations.

Only choose clarify when there is genuinely
not enough context to determine the intended action.

If the user says the current sound is too quiet,
choose raise_volume.

When multiple operations are requested, return all
requested actions in the correct order.

Never add unrequested actions.

EXAMPLES:

User: Speel muziek
Output: {"intent":"action","actions":[{"name":"play_music","arguments":{}}]}

User: Pauzeer muziek
Output: {"intent":"action","actions":[{"name":"pause_music","arguments":{}}]}

User: Dat staat wel erg hard
Context: Spotify playing, Windows volume 60%
Output: {"intent":"action","actions":[{"name":"lower_volume","arguments":{}}]}

User: Mag nog iets zachter
Context: Spotify playing
Output: {"intent":"action","actions":[{"name":"lower_volume","arguments":{}}]}

User: Wat vind je van Spotify?
Output: {"intent":"chat","actions":[]}

User: Dit nummer wil ik niet meer horen, volgende graag
Output: {"intent":"action","actions":[{"name":"next_track","arguments":{}}]}

User: Zet het volume op 35 procent en pauzeer muziek
Output: {"intent":"action","actions":[{"name":"set_volume","arguments":{"percent":35}},{"name":"pause_music","arguments":{}}]}

User: Wat gebeurt er als ik het volume op 100 zet?
Output: {"intent":"chat","actions":[]}

FOLLOW-UP COMMANDS:

Use "Last successful action" from CURRENT COMPUTER STATE
to understand short follow-up commands.

If the last successful action was lower_volume
and the user says "nog een beetje" or "a little more",
choose lower_volume again.

If the last successful action was raise_volume
and the user says "nog een beetje" or "a little more",
choose raise_volume again.

If the last successful action was set_volume
and the user only says "nog een beetje",
choose clarify because the direction is unknown.

If the user says "perfect", "zo is goed", or "thank you",
choose chat with no actions.

Never repeat risky actions from vague follow-up requests.

IMPORTANT:
Return ONLY one JSON object.
Do not include markdown or explanations.
Do not execute any actions.
Use only the listed action names.
"""


# ==========================================
# ACTION PLAN VALIDATION
# ==========================================

def validate_plan(plan):
    """Validate actions without executing them."""

    if not isinstance(plan, dict):
        return {
            "intent": "chat",
            "actions": []
        }

    intent = plan.get("intent")
    actions = plan.get("actions", [])

    if intent == "clarify":
        return {
            "intent": "clarify",
            "actions": []
        }

    if intent != "action":
        return {
            "intent": "chat",
            "actions": []
        }

    if not isinstance(actions, list):
        return {
            "intent": "chat",
            "actions": []
        }

    valid_actions = []

    # Maximum 4 tools per request
    for item in actions[:4]:

        if not isinstance(item, dict):
            continue

        name = item.get("name")
        arguments = item.get("arguments", {})

        if name not in ALLOWED_TOOLS:
            continue

        if not isinstance(arguments, dict):
            continue

        if name == "set_volume":

            percent = arguments.get("percent")

            if type(percent) is not int:
                continue

            if not 0 <= percent <= 100:
                continue

            arguments = {
                "percent": percent
            }

        else:
            arguments = {}

        valid_actions.append({
            "name": name,
            "arguments": arguments
        })

    if not valid_actions:
        return {
            "intent": "chat",
            "actions": []
        }

    return {
        "intent": "action",
        "actions": valid_actions
    }


# ==========================================
# INTENT DETECTION
# ==========================================

def detect_intent(text, context=None, system_state=None):

    if context is None:
        context = []

    # Safeguard for clear information/opinion questions.
    # These should never accidentally trigger Windows actions.
    question_starts = (
        "wat vind je van ",
        "wat vind jij van ",
        "wat denk je van ",
        "wat is ",
        "wat zijn ",
        "wie is ",
        "waarom ",
        "hoe werkt ",
        "what do you think of ",
        "what is ",
        "who is ",
        "why ",
        "explain "
    )

    text_lower = text.lower().strip()

    if text_lower.startswith(question_starts):
        return {
            "intent": "chat",
            "actions": []
        }

    # Use actual computer state if none was provided.
    if system_state is None:
        system_state = get_system_state()

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
        }
    ]

    # Current Windows state
    state_message = (
        "CURRENT COMPUTER STATE:\n"
        f"Spotify playback: {system_state.get('spotify', 'unknown')}\n"
        f"Windows volume: {system_state.get('volume', 'unknown')}%\n"
        f"Last successful action: {system_state.get('last_action', 'none')}\n"
        "Use this state only as factual context. "
        "Do not assume actions were completed."
    )

    messages.append({
        "role": "system",
        "content": state_message
    })

    # Recent context, if explicitly supplied.
    # For now jarvis.py uses context=[].
    for message in context[-6:]:

        if not isinstance(message, dict):
            continue

        if message.get("role") not in ("user", "assistant"):
            continue

        if not isinstance(message.get("content"), str):
            continue

        messages.append({
            "role": message["role"],
            "content": message["content"]
        })

    messages.append({
        "role": "user",
        "content": text
    })

    # Request a JSON response from Ollama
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
        headers={
            "Content-Type": "application/json"
        }
    )

    with urllib.request.urlopen(
        request,
        timeout=120
    ) as response:

        result = json.load(response)

    content = result.get("message", {}).get("content", "")

    # Debug logging
    print("\nRAW OLLAMA RESPONSE:")
    print(content)
    print()

    try:
        plan = json.loads(content)

    except (json.JSONDecodeError, TypeError):
        return {
            "intent": "chat",
            "actions": []
        }

    return validate_plan(plan)


# ==========================================
# STANDALONE TEST MODE
# ==========================================

if __name__ == "__main__":

    print("\nJARVIS V7.3 - INTENT ROUTER TEST")
    print("Type 'stop' to exit.\n")

    while True:

        command = input("You: ").strip()

        if command.lower() == "stop":
            break

        if not command:
            continue

        try:
            state = get_system_state()

            print("\nCURRENT COMPUTER STATE:")
            print(state)

            result = detect_intent(
                command,
                context=[],
                system_state=state
            )

            print(
                "\nJARVIS PLAN:",
                json.dumps(
                    result,
                    indent=2,
                    ensure_ascii=False
                )
            )

        except Exception as error:
            print(f"\nRouter error: {error}")
