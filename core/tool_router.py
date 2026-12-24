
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


def detect_tool(text, context=None):

    if context is None:
        context = []

    system_prompt = (
        "You are JARVIS, an intelligent Windows assistant. "
        "The user speaks Dutch or English. "
        "Understand the user's INTENT, not just keywords. "
        "Use recent conversation context to resolve references. "
        "Use tools only when the user actually wants an action. "
        "Statements about an active task may imply an action, "
        "but do not act on ambiguous statements. "
        "Questions asking for information or opinions "
        "usually require NO tools. "
        "For example, 'What do you think of Spotify?' "
        "is a question, NOT a request to open Spotify. "
        "If music is playing and the user says "
        "'It's too loud', use lower_volume. "
        "If the user says 'Play music', use play_music. "
        "If the user says 'Pause the music', use pause_music. "
        "Do not confuse playing music with skipping a track. "
        "When multiple actions are requested, return "
        "all necessary tool calls in the requested order. "
        "Never invent arguments or additional actions. "
        "Never use a tool merely because its name "
        "or description matches a word in the message. "
        "If the intent is unclear, select no tools."
    )

    messages = [
        {"role": "system", "content": system_prompt}
    ]

    # Maximaal zes recente gespreksberichten
    for message in context[-6:]:
        if (
            isinstance(message, dict)
            and message.get("role") in ("user", "assistant")
            and isinstance(message.get("content"), str)
        ):
            messages.append({
                "role": message["role"],
                "content": message["content"]
            })

    messages.append({
        "role": "user",
        "content": text
    })

    payload = json.dumps({
        "model": MODEL,
        "messages": messages,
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

    allowed = {
        "open_spotify",
        "play_music",
        "pause_music",
        "next_track",
        "set_volume",
        "lower_volume",
        "raise_volume"
    }

    selected_tools = []

    for call in calls[:4]:

        function = call.get("function", {})
        name = function.get("name")
        arguments = function.get("arguments", {})

        if name not in allowed:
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

        selected_tools.append({
            "name": name,
            "arguments": arguments
        })

    return selected_tools

if __name__ == "__main__":

    test_context = []

    while True:
        command = input("Testopdracht: ").strip()

        if command.lower() == "stop":
            break

        try:
            result = detect_tool(command, test_context)
            print("Ollama kiest:", result)

            test_context.append({
                "role": "user",
                "content": command
            })

            if result:
                test_context.append({
                    "role": "assistant",
                    "content": (
                        "Selected actions: "
                        + ", ".join(
                            tool["name"] for tool in result
                        )
                    )
                })

        except Exception as error:
            print("Fout:", error)