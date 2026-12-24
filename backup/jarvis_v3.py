
import json
import os
import urllib.request
import urllib.error
import wave
import tempfile

import pyttsx3
import sounddevice as sd
import numpy as np
from faster_whisper import WhisperModel

MODEL = "llama3.2:3b"
MEMORY_FILE = "jarvis_memory.json"

SYSTEM_PROMPT = (
    "Jij bent JARVIS, mijn persoonlijke AI-assistent. "
    "Je spreekt Nederlands, bent intelligent, direct en behulpzaam. "
    "Je gebruikt eerdere gesprekken om de gebruiker beter te helpen. "
    "Verzin geen feiten wanneer je iets niet weet."
)


voice = pyttsx3.init()
voice.setProperty("rate", 175)
voice.setProperty("volume", 1.0)

def speak(text):
    voice.say(text)
    voice.runAndWait()


# Spraakherkenning draait lokaal op je pc
whisper = WhisperModel(
    "base",
    device="cpu",
    compute_type="int8"
)

def listen():
    print("\n🎤 Jarvis luistert 7 seconden...")

    sample_rate = 16000
    duration = 7

    audio = sd.rec(
        int(duration * sample_rate),
        samplerate=sample_rate,
        channels=1,
        dtype="int16"
    )
    sd.wait()

    with tempfile.NamedTemporaryFile(
        suffix=".wav", delete=False
    ) as temp:
        audio_file = temp.name

    try:
        with wave.open(audio_file, "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(sample_rate)
            wav.writeframes(audio.tobytes())

        segments, info = whisper.transcribe(
            audio_file,
            language="nl",
            vad_filter=True
        )

        text = " ".join(
            segment.text for segment in segments
        ).strip()

        print(f"Jij zei: {text}")
        return text

    finally:
        os.remove(audio_file)




def load_memory():
    if os.path.exists(MEMORY_FILE):
        try:
            with open(MEMORY_FILE, "r", encoding="utf-8") as file:
                saved = json.load(file)

            if isinstance(saved, list):
                valid = [
                    item for item in saved
                    if isinstance(item, dict)
                    and item.get("role") in ("user", "assistant")
                    and isinstance(item.get("content"), str)
                ]
                return valid
        except (OSError, json.JSONDecodeError):
            print("Geheugen kon niet worden geladen.")

    return []


def save_memory(history):
    temporary = MEMORY_FILE + ".tmp"

    with open(temporary, "w", encoding="utf-8") as file:
        json.dump(history, file, ensure_ascii=False, indent=2)

    os.replace(temporary, MEMORY_FILE)


history = load_memory()

print("JARVIS V2 is gestart.")
print(f"{len(history)} eerdere berichten geladen.")
print("Typ 'stop' om af te sluiten.\n")

while True:
    user_input = input(
        "Jij (enter=spreken):"
    ).strip()

    if not user_input:
        user_input = listen() 

    
# Controleer stopcommando's na tekst- of spraakinvoer
    if user_input.strip().lower().rstrip(".!?") in (
        "stop",
        "exit",
        "jarvis stop",
        "stop jarvis",
        "afsluiten",
        "sluit af"
    ):
        print("JARVIS: Tot later.")
        speak("Tot later.")
        break


    if not user_input:
        print("Jarvis heeft njiets gehoord.")
        continue



    if not user_input:
        continue

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT}
    ] + history + [
        {"role": "user", "content": user_input}
    ]

    payload = json.dumps({
        "model": MODEL,
        "messages": messages,
        "stream": False
    }).encode("utf-8")

    request = urllib.request.Request(
        "http://localhost:11434/api/chat",
        data=payload,
        headers={"Content-Type": "application/json"}
    )

    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            result = json.load(response)

        answer = result["message"]["content"]

        history.append({
            "role": "user",
            "content": user_input
        })

        history.append({
            "role": "assistant",
            "content": answer
        })

        print(f"\nJARVIS: {answer}\n")
        save_memory(history)

        speak(answer)

    except (urllib.error.URLError, TimeoutError, OSError, KeyError) as error:
        print(f"\nEr is iets misgegaan: {error}\n")
