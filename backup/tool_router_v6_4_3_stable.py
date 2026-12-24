
import json
import urllib.request

MODEL = "llama3.2:3b"

TOOLS = [  
    {
        "type": "function",
        "function": {
            "name": "play_music",
            "description": (
                "Start or resume music playback. "
                "Use when the user says 'speel muziek', "
                "'speel een nummer af', 'start muziek', "
                "'play music', 'resume playback'. "
                "NEVER use next_track for these commands."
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
            "Skip the CURRENT song and play the NEXT song. "
            "ONLY use this when the user explicitly wants to skip, "
            "change songs, or go to the next track. "
            "Examples: 'volgend nummer', 'skip dit nummer', "
            "'ander liedje', 'next song'. "
            "NEVER use for 'speel een nummer af', "
            "'speel muziek', 'play music', or 'start playback'."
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
        return []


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
                "When the user requests multiple Windows actions, "
                "select ALL necessary tools, one call per action. "
                "Keep the tool calls in the order requested by the user. "
                "Never add actions that the user did not request. "
                "Use no tools for general knowledge questions. " 
                "If the user asks a general question, select NO tool. "
                "If the user says they dislike the current song, "
                "select next_track. "
                "If the user says 'speel een nummer af', 'speel muziek', "
                "or 'play music', they want to START or RESUME playback, "
                "NOT skip to another song. "
                "NEVER select next_track for these commands. "
                "Only select next_track when the user explicitly wants "
                "the next or a different song. "
                "If the user asks to play or resume music, select play_music. "
                "Never select next_track for a general playback request. "
                "If the user says the music is too loud, select lower_volume. "
                "Never confuse music playback with volume adjustment."
                "If the user says the volume is too low or too quiet, "
                "select raise_volume. "
                "Use set_volume whenever the user explicitly requests a volume percentage. "
                "Treat '40 procent', '40 percent', and '40%' as the same value. "
                "Convert the stated percentage to an integer argument named percent. "
                "If the user asks to open Spotify, set volume to 40 percent, and skip a song, "
                "you MUST return three tool calls: open_spotify, set_volume with percent 40, and next_track. "
                "Do not omit requested actions when multiple actions appear in one sentence. "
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
        return []

    allowed = {
        "open_spotify",
        "set_volume",
        "lower_volume",
        "pause_music",
        "next_track",
        "raise_volume",
        "play_music"
    }

    selected_tools = []

    # Maximaal 4 acties per opdracht
    for call in calls[:4]:

        if not isinstance(call, dict):
            continue

        function = call.get("function", {})

        if not isinstance(function, dict):
            continue

        name = function.get("name")
        arguments = function.get("arguments", {})

        # Alleen vooraf toegestane tools
        if name not in allowed:
            continue

        if not isinstance(arguments, dict):
            continue

        # Volumepercentage controleren
        if name == "set_volume":

            percent = arguments.get("percent")

            if type(percent) is not int:
                continue

            if not 0 <= percent <= 100:
                continue

            arguments = {"percent": percent}

        else:
            # Tools zonder parameters
            arguments = {}

        selected_tools.append({
            "name": name,
            "arguments": arguments
        })

    return selected_tools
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
