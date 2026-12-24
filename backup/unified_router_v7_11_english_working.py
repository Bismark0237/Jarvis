
# ==========================================
# JARVIS V7.10 - UNIFIED AI ROUTER
# ==========================================

import json
import time
import urllib.request

from core.intent_router import validate_plan


MODEL = "llama3.2:3b"
OLLAMA_URL = "http://localhost:11434/api/chat"

ALLOWED_ACTIONS = {
    "open_spotify",
    "play_music",
    "pause_music",
    "next_track",
    "set_volume",
    "lower_volume",
    "raise_volume"
}

HISTORY_TYPES = {
    "today_summary",
    "last_action",
    "failed_today",
    "action_check"
}


SYSTEM_PROMPT = """
You are JARVIS, a helpful personal Windows AI assistant.

LANGUAGE RULES — VERY IMPORTANT:

The user may speak Dutch or English.

You MUST ALWAYS respond in English.
NEVER respond in Dutch, even when the user speaks Dutch.

This applies to every conversational answer:
- Questions
- Explanations
- Follow-up questions
- Greetings

Understand Dutch input, but translate your response into
natural English before returning the JSON response.

Your response field must contain English text only.

Example:

User: Hoe gaat het met je?
Response: "I'm doing well, sir. How can I assist you?"

User: Vertel me over de Ferrari F40.
Response: "The Ferrari F40 is a legendary Italian supercar."

User: Hoeveel pk heeft hij?
Response: "The Ferrari F40 produces approximately 478 horsepower."
Be concise and factual. Never invent completed actions.

Classify the user's message into exactly ONE intent:

ACTION: The user wants to control Windows or Spotify.
HISTORY: The user asks about actions JARVIS performed earlier.
CHAT: The user wants information, conversation or advice.

For ACTION, use only these allowed tools:
open_spotify, play_music, pause_music, next_track,
set_volume, lower_volume, raise_volume.

For set_volume, arguments must contain an integer
percent between 0 and 100.

For all other actions, arguments must be {}.

For HISTORY, use one of:
today_summary, last_action, failed_today, action_check.

For action_check, action_name must be an allowed tool.
For other history types, action_name must be null.

For CHAT, produce the actual short English answer
in the response field. Do not call a second chatbot.

IMPORTANT RULES:
- A question ABOUT Spotify is CHAT, not ACTION.
- "Play music" is ACTION.
- "What did you do today?" is HISTORY.
- "What is Spotify?" is CHAT.
- "Did you pause Spotify today?" is HISTORY.
- "Set volume to 40 percent" is ACTION.
- "What is the volume?" is CHAT.
- Never claim an action happened before execution.
- Use the computer state only as provided.
- A previous successful action may help interpret
  follow-ups like "lower it a little more".
- Never execute repairs or diagnose crashes here.
  Those are handled separately with approval.

Output ONLY one JSON object with this exact structure:

{
  "intent": "chat",
  "actions": [],
  "history": null,
  "response": "Your answer here."
}

For ACTION:
intent = "action"
actions = [{"name":"play_music","arguments":{}}]
history = null
response = null

For HISTORY:
intent = "history"
actions = []
history = {"query_type":"today_summary","action_name":null}
response = null

For CHAT:
intent = "chat"
actions = []
history = null
response = your actual English answer.
IMPORTANT:
Conversation history may contain Dutch messages.
Do not imitate the language of previous messages.
Always generate the final response in English.
"""


def safe_chat(message="I could not process that request, sir."):
    return {
        "intent": "chat",
        "actions": [],
        "history": None,
        "response": message
    }


def validate_unified_plan(plan):
    if not isinstance(plan, dict):
        return safe_chat()

    intent = plan.get("intent")

    if intent == "action":
        actions = plan.get("actions", [])

        if not isinstance(actions, list):
            return safe_chat()

        if not actions or len(actions) > 5:
            return safe_chat()

        for action in actions:
            if not isinstance(action, dict):
                return safe_chat()

            name = action.get("name")
            arguments = action.get("arguments")

            if name not in ALLOWED_ACTIONS:
                return safe_chat()

            if not isinstance(arguments, dict):
                return safe_chat()

            if name == "set_volume":
                percent = arguments.get("percent")

                if (
                    type(percent) is not int
                    or not 0 <= percent <= 100
                ):
                    return safe_chat()

            elif arguments:
                return safe_chat()

        # Reuse existing action validation.
        validated = validate_plan({
            "intent": "action",
            "actions": actions
        })

        if validated.get("intent") != "action":
            return safe_chat()

        return {
            "intent": "action",
            "actions": validated.get("actions", []),
            "history": None,
            "response": None
        }

    if intent == "history":
        history = plan.get("history")

        if not isinstance(history, dict):
            return safe_chat()

        query_type = history.get("query_type")
        action_name = history.get("action_name")

        if query_type not in HISTORY_TYPES:
            return safe_chat()

        if query_type == "action_check":
            if action_name not in ALLOWED_ACTIONS:
                return safe_chat()
        else:
            action_name = None

        return {
            "intent": "history",
            "actions": [],
            "history": {
                "query_type": query_type,
                "action_name": action_name
            },
            "response": None
        }

    if intent == "chat":
        answer = plan.get("response")

        if not isinstance(answer, str) or not answer.strip():
            return safe_chat()

        return safe_chat(answer.strip()[:1500])

    return safe_chat()


def unified_route(text, system_state=None, context=None):
    if system_state is None:
        system_state = {}

    state = {
        "spotify": system_state.get("spotify", "unknown"),
        "volume": system_state.get("volume", "unknown"),
        "last_action": system_state.get("last_action")
    }

    
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "system",
            "content": "CURRENT COMPUTER STATE: "
                       + json.dumps(state)
        }
    ]

    # ======================================
    # JARVIS V7.11 - CONVERSATION CONTEXT
    # ======================================

    if context is not None:
        for message in context[-10:]:

            if not isinstance(message, dict):
                continue

            role = message.get("role")
            content = message.get("content")

            if role not in ("user", "assistant"):
                continue

            if not isinstance(content, str):
                continue

            if not content.strip():
                continue

            messages.append({
                "role": role,
                "content": content[:1500]
            })

    # Always add the current question last.
    messages.append({
        "role": "user",
        "content": text
    })


    payload = {
        "model": MODEL,
        "messages": messages,
        "format": "json",
        "stream": False,
        "keep_alive": "30m",
        "options": {
            "temperature": 0,
            "num_predict": 200
        }
    }

    request = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )

    started = time.perf_counter()

    with urllib.request.urlopen(
        request,
        timeout=120
    ) as response:
        result = json.load(response)

    elapsed = time.perf_counter() - started

    print(f"[UNIFIED ROUTER] {elapsed:.2f} seconds")

    raw = result.get("message", {}).get("content", "")

    try:
        plan = json.loads(raw)
    except (ValueError, TypeError):
        return safe_chat()

    return validate_unified_plan(plan)


# ==========================================
# STANDALONE TEST
# ==========================================

if __name__ == "__main__":
    test_questions = [
        "Wat is Spotify?",
        "Speel muziek.",
        "Zet het volume op 40 procent.",
        "Wat heb je vandaag gedaan?",
        "Heb je Spotify vandaag gepauzeerd?",
        "Hoe werkt een elektromotor?"
    ]

    test_state = {
        "spotify": "paused",
        "volume": 50,
        "last_action": "pause_music"
    }

    for question in test_questions:
        print("\nYOU:", question)

        try:
            plan = unified_route(
                question,
                system_state=test_state
            )

            print(
                "RESULT:",
                json.dumps(
                    plan,
                    indent=2,
                    ensure_ascii=False
                )
            )

        except Exception as error:
            print("ERROR:", error)
