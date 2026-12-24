
import json
import urllib.request

MODEL = "llama3.2:3b"

TOOLS = [  
{
    "type": "function",
    "function": {
        "name": "raise_volume",
        "description": (
            "Increase the current Windows volume by 15 percentage points. "
            "Use when the user says the music is too quiet, "
            "the volume is too low, or asks to make the sound louder. "
            "Examples: 'de muziek staat te zacht', "
            "'zet het geluid harder', 'turn it up'."
        ),
        "parameters": {
            "type": "object",
            "properties": {},
            "required": []
        }
    }
},

{
    "type": "function",
    "function": {
        "name": "next_track",
        "description": (
            "Skip to the next song or track. "
            "Use when the user wants another song, "
            "dislikes the current song, or says "
            "volgend nummer, ander liedje, skip."
        ),
        "parameters": {
            "type": "object",
            "properties": {},
            "required": []
        }
    }
},

    {
        "type": "function",
        "function": {
            "name": "open_spotify",
            "description": "Open de Spotify-app op Windows.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "set_volume",
            "description": "Zet het Windows-volume op een bepaald percentage.",
            "parameters": {
                "type": "object",
                "properties": {
                    "percent": {
                        "type": "integer",
                        "description": "Volume van 0 tot 100 procent."
                    }
                },
                "required": ["percent"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "lower_volume",
            "description": "Verlaag het Windows-volume wanneer de gebruiker zegt dat het geluid te hard staat.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "pause_music",
            "description": "Pauzeer of hervat de huidige muziek met de mediatoets.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    }
]


def detect_tool(text):

    text_lower = text.lower().strip()

    # Algemene vragen mogen geen Windows-acties uitvoeren
    question_starts = (
        "wat is ",
        "wat zijn ",
        "hoe werkt ",
        "hoe gebruik ik ",
        "wie is ",
        "waarom ",
        "wanneer ",
        "vertel me over ",
        "what is ",
        "how does ",
        "explain "
    )

    if text_lower.startswith(question_starts):
        return None


    # Voorkom dat algemene kennisvragen Windows-acties uitvoeren
    text_lower = text.lower().strip()

    question_patterns = [
        "wat is",
        "wie is",
        "waar is",
        "wanneer",
        "waarom",
        "hoe werkt",
        "vertel me",
        "leg uit",
        "what is",
        "who is",
        "why",
        "explain"
    ]

    # Alleen bij duidelijke Windows-acties mag een tool gekozen worden
    action_words = [
        "spotify",
        "muziek",
        "volume",
        "geluid",
        "harder",
        "zachter",
        "pauzeer",
        "hervat",
        "nummer",
        "music",
        "sound",
        "pause",
        "resume"
    ]

    is_question = any(
        text_lower.startswith(pattern)
        for pattern in question_patterns
    )

    has_action = any(
        word in text_lower
        for word in action_words
    )

    if is_question and not has_action:
        return None


    payload = json.dumps({
        "model": MODEL,
        "messages": [
            {
                "role": "system",
                "content": (
                (
                "You are JARVIS's Windows tool router. "
                "The user speaks Dutch or English. "
                "Only select a tool when the requested action is clear. "
                "If the user asks a general question, select NO tool. "
                "If the user says they dislike the current song, "
                "select next_track. "
                "If the user wants another song, select next_track. "
                "If the user says the music is too loud, select lower_volume. "
                "Never confuse music playback with volume adjustment."
                "If the user says the volume is too low or too quiet, "
                "select raise_volume. "
                "Never select set_volume unless an explicit percentage is given. " 
                "If you are uncertain, do not select any tool. "
                "Never invent arguments."
            )

                )
            },
            {
                "role": "user",
                "content": text
            }
        ],
        "tools": TOOLS,
        "stream": False,
        "options": {
            "temperature": 0
        }
    }).encode("utf-8")

    request = urllib.request.Request(
        "http://localhost:11434/api/chat",
        data=payload,
        headers={"Content-Type": "application/json"}
    )

    with urllib.request.urlopen(
        request, timeout=120
    ) as response:
        result = json.load(response)

    calls = result.get("message", {}).get("tool_calls", [])

    if not calls:
        return None

    # Voorlopig voeren we maximaal één tool uit.
    function = calls[0].get("function", {})
    name = function.get("name")
    arguments = function.get("arguments", {})

    allowed = {
        "open_spotify",
        "set_volume",
        "lower_volume",
        "pause_music",
        "next_track",
        "raise_volume"
    }

    if name not in allowed:
        return None

    if not isinstance(arguments, dict):
        return None

    if name == "set_volume":
        percent = arguments.get("percent")
        if type(percent) is not int or not 0 <= percent <= 100:
            return None

    return {
        "name": name,
        "arguments": arguments
    }


if __name__ == "__main__":
    while True:
        command = input("Testopdracht: ").strip()

        if command.lower() == "stop":
            break

        try:
            result = detect_tool(command)
            print("Ollama kiest:", result)
        except Exception as error:
            print("Fout:", error)
