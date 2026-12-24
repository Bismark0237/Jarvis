
import json
import os
import urllib.request
import urllib.error
import wave
import tempfile
import subprocess
import sys
import winsound
import webbrowser
import re
from pycaw.pycaw import AudioUtilities
import pyautogui
import ctypes
from collections import deque
from openwakeword.model import Model
from tool_router import detect_tool
import time
from music_control import play_music, pause_music
from intent_router import detect_intent
from system_state import get_system_state

import sounddevice as sd
import numpy as np
from faster_whisper import WhisperModel

MODEL = "llama3.2:3b"
MEMORY_FILE = "jarvis_memory.json"



SYSTEM_PROMPT = """
You are JARVIS, my personal AI assistant.

The user speaks Dutch.
You understand Dutch, but you MUST ALWAYS respond in English.

STRICT RULES:
- Every response must be in English.
- Never answer in Dutch.
- Never copy the language of the user.
- Keep answers natural, clear and concise.
- Do not claim to have performed actions you haven't performed.

Example:
User: Hoe gaat het met je?
Assistant: I'm doing very well, sir. How may I assist you?
"""





# Spraakherkenning draait lokaal op je pc

whisper = WhisperModel(
    "small",
    device="cpu",
    compute_type="int8"
)


VOICE_MODEL = "en_US-ryan-medium"

def speak(text):
    with tempfile.TemporaryDirectory() as folder:
        audio_file = os.path.join(folder, "jarvis_voice.wav")

        subprocess.run(
            [
                sys.executable,
                "-m", "piper",
                "-m", VOICE_MODEL,
                "-f", audio_file,
                "--", text
            ],
            check=True
        )

        winsound.PlaySound(
            audio_file,
            winsound.SND_FILENAME
        )


def listen():
    sample_rate = 16000
    block_size = 1600  # 0,1 seconde
    max_duration = 12
    silence_duration = 1.3
    calibration_duration = 0.3

    print("\n🎤 Listening...")

    frames = []
    pre_buffer = deque(maxlen=3)

    recording = False
    silence_time = 0.0
    elapsed = 0.0

    try:
        with sd.InputStream(
            samplerate=sample_rate,
            channels=1,
            dtype="int16",
            blocksize=block_size
        ) as stream:

            # Meet eerst kort het achtergrondgeluid
            noise_levels = []

            for _ in range(
                int(calibration_duration * 10)
            ):
                block, _ = stream.read(block_size)

                rms = np.sqrt(
                    np.mean(
                        block.astype(np.float32) ** 2
                    )
                )
                noise_levels.append(rms)

            background = np.median(noise_levels)

            threshold = max(
                180,
                background * 3
            )

            while elapsed < max_duration:
                block, _ = stream.read(block_size)
                elapsed += 0.1

                rms = np.sqrt(
                    np.mean(
                        block.astype(np.float32) ** 2
                    )
                )

                speaking = rms > threshold

                if not recording:
                    pre_buffer.append(block.copy())

                    if speaking:
                        recording = True
                        frames.extend(pre_buffer)
                        print("🔴 Recording...")

                else:
                    frames.append(block.copy())

                    if speaking:
                        silence_time = 0.0
                    else:
                        silence_time += 0.1

                    if silence_time >= silence_duration:
                        print("✅ Speech finished.")
                        break

        if not recording:
            return ""

        audio = np.concatenate(frames)

        with tempfile.NamedTemporaryFile(
            suffix=".wav",
            delete=False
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
                task="transcribe",
                beam_size=5,
                vad_filter=True,
                condition_on_previous_text=False,
                initial_prompt=(
                    "Dit is een gesprek met Jarvis. "
                    "Commando's zijn: open Spotify, "
                    "pauzeer Spotify, speel muziek af, volgend nummer, "
                    "volume 40 procent, stop Jarvis."
                )
            )

            text = " ".join(
                segment.text for segment in segments
            ).strip()

            print(f"Jij zei: {text}")
            return text

        finally:
            os.remove(audio_file)

    except Exception as error:
        print(f"Microphone error: {error}")
        return ""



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


def set_volume(percent):
    percent = max(0, min(100, percent))

    device = AudioUtilities.GetSpeakers()
    volume = device.EndpointVolume
    volume.SetMasterVolumeLevelScalar(
        percent / 100,
        None
    )

    print(f"Windows volume: {percent}%")
    speak(f"Volume set to {percent} percent.")


def media_key(key_code):
    user32 = ctypes.windll.user32

    # Toets indrukken
    user32.keybd_event(key_code, 0, 0, 0)

    # Toets loslaten
    user32.keybd_event(key_code, 0, 0x0002, 0)


def control_music(action):
    if action == "playpause":
        media_key(0xB3)

    elif action == "next":
        media_key(0xB0)

    elif action == "previous":
        media_key(0xB1)




def handle_command(text):
    command = text.lower().strip().rstrip(".!?")

    spotify_commands = [
        "open spotify",
        "open spotify alsjeblieft",
        "jarvis open spotify",
        "start spotify",
        "open de spotify app"
    ]

    if command in spotify_commands:
        try:
            os.startfile("spotify:")
        except OSError:
            webbrowser.open("https://open.spotify.com")

        print("JARVIS: Opening Spotify.")
        speak("Certainly, sir. Opening Spotify.")
        return True


    # Herken Nederlandse en Engelse volumecommando's
    volume_words = [
        "volume", "geluid", "sound"
    ]

    if any(word in command for word in volume_words):
        numbers = re.findall(r"\d+", command)

        if numbers:
            percent = int(numbers[0])
            set_volume(percent)
            return True


    # Muziek pauzeren of hervatten

# Muziek afspelen of hervatten
    if any(phrase in command for phrase in [
        "speel muziek",
        "speel een nummer af",
        "hervat muziek",
        "hervat spotify",
        "play music",
        "resume music",
        "resume playback"
    ]):
        return play_music()


# Muziek pauzeren
    if any(phrase in command for phrase in [
        "pauzeer muziek",
        "pauzeer spotify",
        "pause music",
        "pause spotify",
        "stop muziek",
        "stop spotify",
        "stop met afspelen"
    ]):
        return pause_music()

    if any(phrase in command for phrase in [
        "volgend nummer",
        "volgende liedje",
        "next song",
        "next track"
    ]):
        control_music("next")
        speak("Skipping to the next track.")
        return True


    # Geluid dempen of weer aanzetten
    if any(phrase in command for phrase in [
        "zet geluid uit",
        "zet geluid aan",
        "mute",
        "unmute"
    ]):
        pyautogui.press("volumemute")
        print("Windows mute-status omgeschakeld.")
        return True


    return False



wake_model = Model(
    wakeword_models=["hey_jarvis"],
    inference_framework="onnx"
)

def wait_for_jarvis():
    print("\nWaiting for 'Hey Jarvis'...")

    wake_model.reset()

    with sd.InputStream(
        samplerate=16000,
        channels=1,
        dtype="int16",
        blocksize=1280
    ) as stream:

        while True:
            audio, overflowed = stream.read(1280)

            if overflowed:
                continue

            predictions = wake_model.predict(
                audio.flatten().astype(np.int16)
            )

            if any(
                score >= 0.5
                for score in predictions.values()
            ):
                print("Wake word detected!")
                wake_model.reset()
                return


def execute_ai_tool(tool):
    if tool is None:
        return False

    name = tool["name"]
    args = tool["arguments"]

    try:
        if tool["name"] == "play_music":
            return play_music()
        if tool["name"] == "pause_music":
            return pause_music()
        if name == "open_spotify":
            try:
                os.startfile("spotify:")
            except OSError:
                webbrowser.open("https://open.spotify.com")

            speak("Opening Spotify, sir.")
            return True

        elif name == "set_volume":
            percent = args["percent"]
            set_volume(percent)
            return True

        elif name == "lower_volume":
            device = AudioUtilities.GetSpeakers()
            volume = device.EndpointVolume

            current = volume.GetMasterVolumeLevelScalar()
            new_percent = max(
                0,
                round(current * 100) - 15
            )

            set_volume(new_percent)
            return True

        elif name == "pause_music":
            control_music("playpause")
            speak("Music playback toggled, sir.")
            return True

        elif name == "raise_volume":
            device = AudioUtilities.GetSpeakers()
            volume = device.EndpointVolume

            current = volume.GetMasterVolumeLevelScalar()
            new_percent = min(
                100,
                round(current * 100) + 15
            )

            set_volume(new_percent)
            return True
        
    except Exception as error:
        print(f"Tool execution error: {error}")
        speak("Sorry, sir. I couldn't complete that action.")
        return True

    return False


# ==========================================
# JARVIS V6.3 - CONVERSATION MODE
# ==========================================

CONVERSATION_TIMEOUT = 30

conversation_active = False
conversation_deadline = None

while True:

    # ======================================
    # 1. STANDBY / CONVERSATION MODE
    # ======================================

    if not conversation_active:

        print("\n[STANDBY] Say 'Hey Jarvis'...")

        wait_for_jarvis()

        conversation_active = True
        conversation_deadline = None

        print("[CONVERSATION MODE] Activated")
        speak("Yes, sir?")

    else:

        # Nieuwe 30 seconden starten na
        # het verwerken van een opdracht.
        if conversation_deadline is None:
            conversation_deadline = (
                time.monotonic() + CONVERSATION_TIMEOUT
            )

        # Controleren of de tijd voorbij is.
        if time.monotonic() >= conversation_deadline:

            print("[STANDBY] Conversation timed out.")

            conversation_active = False
            conversation_deadline = None

            continue

    # ======================================
    # 2. LUISTEREN
    # ======================================

    print("\nReady for your command...")

    user_input = listen()

    if not user_input:
        continue

    user_input = user_input.strip()

    if user_input.lower().startswith("jarvis "):
        user_input = user_input[7:].strip()

    if not user_input:
        continue

    command = user_input.lower().rstrip(".!?").strip()

    # ======================================
    # 3. CONVERSATION MODE AFSLUITEN
    # ======================================

    sleep_commands = (
        "go to sleep",
        "go back to sleep",
        "sleep",
        "ga slapen",
        "terug naar standby",
        "stop listening",
        "stop met luisteren",
    )

    if command in sleep_commands:

        print("[STANDBY] Going to sleep.")
        speak("Going to sleep, sir.")

        conversation_active = False
        conversation_deadline = None

        continue

    # ======================================
    # 4. JARVIS VOLLEDIG AFSLUITEN
    # ======================================

    stop_commands = (
        "stop",
        "exit",
        "jarvis stop",
        "stop jarvis",
        "afsluiten",
        "sluit af",
    )

    if command in stop_commands:

        print("JARVIS: See you later.")
        speak("See you later, sir.")

        break

    # Er is een geldige opdracht ontvangen.
    # Na de verwerking start een nieuwe
    # periode van 30 seconden.
    conversation_deadline = None

    # ======================================
    # 5. PYTHON COMMANDS
    # ======================================

# AI-router eerst, zodat samengestelde opdrachten
# niet door handle_command worden afgebroken.

    actions_executed = False

    # ======================================
    # JARVIS V7.4 - CONTEXT-AWARE ROUTER
    # ======================================

    try:
        current_state = get_system_state()

        plan = detect_intent(
            user_input,
            context=[],
            system_state=current_state
        )

        print(f"AI action plan: {plan}")

    except Exception as error:
        print(f"Intent router error: {error}")

        # Bij een routerfout geen Windows-acties uitvoeren.
        plan = {
            "intent": "chat",
            "actions": []
        }

    if plan["intent"] == "action" and plan["actions"]:

        results = []

        for tool in plan["actions"]:

            name = tool["name"]

            try:
                success = bool(execute_ai_tool(tool))

            except Exception as error:
                print(f"Tool error ({name}): {error}")
                success = False

            results.append({
                "name": name,
                "success": success
            })

        print("ACTION RESULTS:")

        for item in results:
            status = "SUCCESS" if item["success"] else "FAILED"
            print(f"  {item['name']}: {status}")

        # Geen extra chatantwoord genereren
        # nadat Windows-acties zijn afgehandeld.
        continue

    # Geen actie gekozen.
    # De bestaande Ollama-chat hieronder
    # handelt vragen en gesprekken af.


    try:

        with urllib.request.urlopen(
            request,
            timeout=120
        ) as response:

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

    except (
        urllib.error.URLError,
        TimeoutError,
        OSError,
        KeyError
    ) as error:

        print(f"\nEr is iets misgegaan: {error}\n")