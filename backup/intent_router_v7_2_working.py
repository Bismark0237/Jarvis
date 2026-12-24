
import json
import re
import urllib.request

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
}

SYSTEM_PROMPT = """
You are JARVIS, a Windows assistant intent classifier.

Your only task is to classify the user's request
and produce a JSON action plan.

The user speaks Dutch or English.

INTENT RULES:

ACTION:
Use "action" when the user explicitly asks you to do something,
or clearly requests a change to their current computer state.

CHAT:
Use "chat" when the user asks for information, an explanation,
or an opinion without requesting a computer action.

CLARIFY:
Use "clarify" when you cannot determine what action the user wants.

CONTEXT:
Use previous conversation messages to understand references
such as "it", "that", "a little more", or "nog iets zachter".
Never assume an action was completed merely because it was planned.

AVAILABLE ACTIONS:
open_spotify
play_music
pause_music
next_track
set_volume
lower_volume
raise_volume

INTERPRETATION EXAMPLES:

User: Speel muziek
Output: {"intent":"action","actions":[{"name":"play_music","arguments":{}}]}

User: Dat staat wel heel hard
Context: Spotify music is playing
Output: {"intent":"action","actions":[{"name":"lower_volume","arguments":{}}]}

User: Mag nog iets zachter
Context: We are adjusting music volume
Output: {"intent":"action","actions":[{"name":"lower_volume","arguments":{}}]}

User: Wat vind je van Spotify?
Output: {"intent":"chat","actions":[]}

User: Dit nummer wil ik niet meer horen, volgende graag
Output: {"intent":"action","actions":[{"name":"next_track","arguments":{}}]}

User: Zet het volume op 35 procent en pauzeer de muziek
Output: {"intent":"action","actions":[{"name":"set_volume","arguments":{"percent":35}},{"name":"pause_music","arguments":{}}]}

User: Wat gebeurt er als ik het volume op 100 zet?
Output: {"intent":"chat","actions":[]}

IMPORTANT:
Return all explicitly requested actions in their original order.
Do not execute anything.
Do not invent actions.
Only use the listed action names.
For set_volume, percent must be an integer from 0 to 100.
Return ONLY one JSON object.
"""


def validate_plan(plan):
    """Check the model's plan. Never execute it here."""

    if not isinstance(plan, dict):
        return {"intent": "chat", "actions": []}

    actions = plan.get("actions", [])

    if not isinstance(actions, list):
        return {"intent": "chat", "actions": []}

    valid_actions = []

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

            arguments = {"percent": percent}
        else:
            arguments = {}

        valid_actions.append({
            "name": name,
            "arguments": arguments
        })

    if plan.get("intent") != "action":
        return {"intent": "chat", "actions": []}

    if not valid_actions:
        return {"intent": "chat", "actions": []}

    return {
        "intent": "action",
        "actions": valid_actions
    }


def detect_intent(text, context=None, system_state=None):
        # Bescherm duidelijke informatie- en meningsvragen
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
    if context is None:
        context = []

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT}
    ]  

# Actuele systeeminformatie aan Jarvis geven
    if system_state is not None:
        state_message = (
            "CURRENT COMPUTER STATE:\n"
            f"Spotify playback: {system_state.get('spotify', 'unknown')}\n"
            f"Windows volume: {system_state.get('volume', 'unknown')}%\n"
                f"Last successful action: {system_state.get('last_action', 'none')}\n"
            "Use this information to understand follow-up requests. "
            "Do not assume anything beyond these facts."
        )

    messages.append({
        "role": "system",
        "content": state_message
    })

    for item in context[-6:]:
        if (
            isinstance(item, dict)
            and item.get("role") in ("user", "assistant")
            and isinstance(item.get("content"), str)
        ):
            messages.append({
                "role": item["role"],
                "content": item["content"]
            })

    messages.append({"role": "user", "content": text})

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

    with urllib.request.urlopen(request, timeout=120) as response:
        result = json.load(response)

    content = result.get("message", {}).get("content", "")
    print("\nRAW OLLAMA RESPONSE:")
    print(content)
    print()

    try:
        plan = json.loads(content)
    except (json.JSONDecodeError, TypeError):
        return {"intent": "chat", "actions": []}

    return validate_plan(plan)


if __name__ == "__main__":
        # TESTDATA - nog geen echte Windows-status
    test_state = {
        "spotify": "playing",
        "volume": 60,
        "last_action": "play_music"
    }
    print("JARVIS V7.1 — INTENT ROUTER TEST")
    print("Type 'reset' to clear context.")
    print("Type 'stop' to exit.\n")

    context = []

    while True:
        command = input("You: ").strip()

        if command.lower() == "stop":
            break

        if command.lower() == "reset":
            context = []
            print("Context cleared.\n")
            continue

        if not command:
            continue

        try:
            result = detect_intent(
                command,
                context=[],
                system_state=test_state
            )

            print(
                "JARVIS PLAN:",
                json.dumps(result, indent=2, ensure_ascii=False)
            )

            context.append({
                "role": "user",
                "content": command
            })
        except Exception as error:
            print("Router error:", error)
