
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
import time
from piper import PiperVoice
import wave
from actions.action_verifier import verify_application_action
from actions.application_control import open_application
from core.problem_event_bridge import register_confirmed_crash
from core.smart_memory import SmartMemory
from core.unified_router import unified_route
from history.history_answers import make_history_answer
from core.contextual_fix import ContextualFixController
from history.action_history import get_today_history_response
from history.action_logger import log_action
from actions.action_status import determine_action_status
from actions.music_control import play_music, pause_music
from core.system_state import get_system_state
from actions.action_verifier import (
    verify_volume_action,
    verify_spotify_action,
    verify_next_track,
    verify_open_spotify
)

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
    "medium",
    device="cpu",
    compute_type="int8"
)


VOICE_MODEL = "en_US-joe-medium.onnx"
print("[JARVIS] Loading Joe voice model...")

PIPER_VOICE = PiperVoice.load(VOICE_MODEL)

print("[JARVIS] Joe voice ready!")


def speak(text):
    if not text:
        return

    with tempfile.TemporaryDirectory() as folder:
        audio_file = os.path.join(folder, "jarvis_voice.wav")

        with wave.open(audio_file, "wb") as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(
                PIPER_VOICE.config.sample_rate
            )

            for chunk in PIPER_VOICE.synthesize(text):
                import audioop

                wav_file.writeframes(
                audioop.mul(chunk.audio_int16_bytes, 2, 2)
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
                temperature=0.0,
                vad_filter=True,
                vad_parameters={
                    "min_silence_duration_ms": 700,
                    "speech_pad_ms": 400
                },
                condition_on_previous_text=False,
                initial_prompt=(
                    "Dit is een gesprek met Jarvis, een slimme Windows AI-assistent. "
                    "De gebruiker spreekt Nederlands en gebruikt soms Engelse woorden. "
                    "Programma's en onderwerpen zijn Spotify, Chrome, Discord, "
                    "Visual Studio Code, Ollama, OpenAI, Python, Jarvis, "
                    "volume, muziek, computerbesturing en applicaties."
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

print("JARVIS V7.4 is gestart.")
print(f"{len(history)} eerdere berichten geladen.")
print("Say Hey Jarvis to activate.\n")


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




# ==========================================
# JARVIS V7.4 - WAKE WORD AND SAFE TOOL EXECUTION
# ==========================================

CONVERSATION_TIMEOUT = 30

wake_model = Model(
    wakeword_models=["hey_jarvis"],
    inference_framework="onnx"
)


def wait_for_jarvis():
    """Wait for the wake word. Never call the main loop from inside this function."""
    print("\n[STANDBY] Waiting for 'Hey Jarvis'...")
    wake_model.reset()

    with sd.InputStream(
        samplerate=16000,
        channels=1,
        dtype="int16",
        blocksize=1280,
    ) as stream:
        while True:
            audio, _ = stream.read(1280)
            predictions = wake_model.predict(audio.reshape(-1))
            score = max(predictions.values(), default=0.0)
            if score >= 0.5:
                print(f"[WAKE WORD] Detected (score: {score:.2f})")
                return


def execute_ai_tool(tool):
    """Execute only allowlisted tools from the validated intent plan."""
    if not isinstance(tool, dict):
        return False

    name = tool.get("name")
    arguments = tool.get("arguments", {})
    if not isinstance(arguments, dict):
        return False

    if name == "open_spotify":
        try:
            os.startfile("spotify:")
            return True
        except OSError:
            webbrowser.open("https://open.spotify.com")
        print("[ACTION] Opening Spotify")
        speak("Opening Spotify, sir.")
        return True

    if name == "play_music":
        return bool(play_music())

    if name == "pause_music":
        return bool(pause_music())

    if name == "next_track":
        control_music("next")
        print("[ACTION] Next track key sent")
        return True  # Key sent; playback change not independently verified.

    if name == "set_volume":
        percent = arguments.get("percent")
        if type(percent) is not int or not (0 <= percent <= 100):
            return False
        set_volume(percent)
        return True

    if name in ("lower_volume", "raise_volume"):
        device = AudioUtilities.GetSpeakers()
        volume = device.EndpointVolume
        current = round(volume.GetMasterVolumeLevelScalar() * 100)
        delta = -15 if name == "lower_volume" else 15
        new_percent = max(0, min(100, current + delta))
        set_volume(new_percent)
        return True


    # ==========================================
    # JARVIS V7.14.1 - APPLICATION CONTROL
    # ==========================================

    application_actions = {
        "open_edge": "edge",
        "open_chrome": "chrome",
        "open_discord": "discord",
        "open_vscode": "vscode",
    }

    if name in application_actions:

        app = application_actions[name]

        print(f"[APPLICATION] Opening {app}...")

        result = open_application(app)

        print(f"[APPLICATION RESULT] {result}")

        status = result.get("status")

        if status == "SUCCESS":
            return True

        if status == "ALREADY_RUNNING":
            return True

        print(
            f"[APPLICATION ERROR] "
            f"{result.get('message', 'Unknown error')}"
        )

        return False

    print(f"[BLOCKED] Unknown tool: {name}")
    return False


def chat_with_ollama(user_input):
    """Normal conversation; distinct from intent_router.py."""
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT}
    ] + history[-6:] + [
        {"role": "user", "content": user_input}
    ]

    payload = json.dumps({
        "model": MODEL,
        "messages": messages,
        "stream": False,
        "options": {"temperature": 0.2},
    }).encode("utf-8")

    request = urllib.request.Request(
        "http://localhost:11434/api/chat",
        data=payload,
        headers={"Content-Type": "application/json"},
    )

    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            result = json.load(response)

        answer = result["message"]["content"]
        history.append({"role": "user", "content": user_input})
        history.append({"role": "assistant", "content": answer})
        print(f"\nJARVIS: {answer}\n")
        save_memory(history)
        speak(answer)

    except (urllib.error.URLError, TimeoutError, OSError, KeyError,
            ValueError, TypeError) as error:
        print(f"\nOllama chat error: {error}\n")


def main():
    conversation_active = False
    conversation_deadline = None
    last_successful_action = None
    contextual_fix_controller = ContextualFixController()
    conversation_memory = SmartMemory(
        max_messages=12,
        max_context_chars=3500,
        recent_exchanges=3
    )

    while True:
        # JARVIS V7.5 - Action Memory
        last_successful_action = None
        # 1. Wake word / conversation mode
        if not conversation_active:
            wait_for_jarvis()
            conversation_active = True
            conversation_deadline = None
            print("[CONVERSATION MODE] Activated")
            speak("Yes, sir?")
        else:
            if conversation_deadline is None:
                conversation_deadline = time.monotonic() + CONVERSATION_TIMEOUT
            if time.monotonic() >= conversation_deadline:
                print("[STANDBY] Conversation timed out")
                conversation_active = False
                conversation_deadline = None
                continue

        # 2. Capture speech only after Piper has finished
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
        if command in (
            "go to sleep", "go back to sleep", "sleep", "ga slapen",
            "terug naar standby", "stop listening", "stop met luisteren", "dankjewel", "dank je wel", "thanks", "thank you"
        ):
            print("[STANDBY] Going to sleep")
            speak("No problem, sir.")
            conversation_active = False
            conversation_deadline = None
            continue

        if command in ("stop", "exit", "jarvis stop", "sto jarvis",
                       "afsluiten", "sluit af"):
            print("JARVIS: See you later.")
            speak("See you later, sir.")
            break

        # Timer restarts after each real command and after its response.
        conversation_deadline = None
        # ======================================
        # JARVIS V7.7.1 - ACTION HISTORY
        # ======================================

        # ======================================
        # JARVIS V7.7.1 - ACTION HISTORY
        # ======================================

        history_commands = {
            "what did you do today",
            "what have you done today",
            "what actions did you perform today",
            "wat heb je vandaag gedaan",
            "wat heb je gedaan vandaag",
            "wat heb jij vandaag gedaan",
            "wat heb je vandaag uitgevoerd",
            "welke acties heb je vandaag uitgevoerd",
            "welke opdrachten heb je vandaag uitgevoerd"
        }

        clean_command = (
            user_input.lower()
            .strip()
            .rstrip(".!?")
            .strip()
        )

        # ======================================
        # JARVIS V7.9.9 - VOICE CONTROLLED FIX IT
        # ======================================

        try:
            fix_result = contextual_fix_controller.handle(user_input)

            if fix_result["handled"]:

                response = fix_result["response"]

                print(f"\n[JARVIS FIX] {response}\n")

                if fix_result["result"] is not None:
                    print(
                        "[REPAIR RESULT]",
                        fix_result["result"]
                    )

                if response:
                    speak(response)

                continue

        except Exception as fix_error:
            print(f"[VOICE FIX ERROR] {fix_error}")
            speak(
                "Sorry sir, I could not process "
                "the repair request."
            )
            continue


        # 3. Context-aware intent plan; do not run the old keyword router.
        try:
            current_state = get_system_state()

            if not isinstance(current_state, dict):
                current_state = {}

            current_state["last_action"] = last_successful_action

            
            # ======================================
            # JARVIS V7.10 - UNIFIED AI ROUTER
            # ======================================

            plan = unified_route(
                user_input,
                system_state=current_state,
                context=conversation_memory.get_context()
            )
            print("[UNIFIED PLAN]", plan)

            # HISTORY: read the actual action log.
            if plan["intent"] == "history":

                history_answer = make_history_answer(
                    plan["history"]
                )

                if history_answer:
                    speak(history_answer)
                else:
                    speak(
                        "Sorry sir, I could not retrieve "
                        "your action history."
                    )

                continue

            # CHAT: Ollama already generated the answer.
            
            if plan["intent"] == "chat":

                response = plan.get("response")

                if response:
                    print(f"\nJARVIS: {response}\n")

                    # Remember this completed conversation.
                    conversation_memory.add_exchange(
                        user_input,
                        response
                    )

                    print(
                        f"[MEMORY] "
                        f"{conversation_memory.count()} messages"
                    )

                    speak(response)

                continue


            # ACTION: continue to existing action execution.
            # Do not change the existing verifier,
            # logger or notification code.

            print(f"\nAI action plan: {plan}")
        except Exception as error:
            print(f"[ROUTER ERROR] {error}")
            # Fail closed: do not execute a Windows action when uncertain.
            speak("I couldn't check that request safely, sir.")
            continue

        if not isinstance(plan, dict):
            print("[ROUTER] Invalid plan returned; no action taken")
            continue

        # 4. Clarification is not an instruction to execute anything.
        if plan.get("intent") == "clarify":
            speak("Could you clarify what you would like me to do, sir?")
            continue

        # 5. Execute explicitly validated actions, one by one.
        actions = plan.get("actions", [])
        if plan.get("intent") == "action":
            if not isinstance(actions, list) or not actions:
                print("[ROUTER] Empty/invalid action plan")
                speak("I couldn't determine a safe action, sir.")
                continue

            results = []
            for tool in actions[:4]:
                name = tool.get("name", "unknown") if isinstance(tool, dict) else "unknown"
                try:
                    # Bewaar de toestand vóór de actie
                    
                    # ======================================
                    # JARVIS V7.6.1 - ACTION VERIFICATION
                    # ======================================

                    before_state = get_system_state()

                    execution_success = bool(execute_ai_tool(tool))

                    verified = False
                    verification = None

                    volume_tools = {
                        "set_volume",
                        "lower_volume",
                        "raise_volume"
                    }

                    spotify_tools = {
                        "play_music",
                        "pause_music"
                    }

                    track_tools = {
                        "next_track"
                    }

                    if execution_success:

                        if name in volume_tools:

                            after_state = get_system_state()

                            verification = verify_volume_action(
                                tool,
                                before_state,
                                after_state
                            )

                            verified = verification["verified"]

                            print(
                                f"Verification ({name}): "
                                f"{verification['message']}"
                            )

                        elif name in spotify_tools:

                            # Geef Windows kort de tijd
                            # om de status bij te werken.
                            time.sleep(0.5)

                            after_state = get_system_state()

                            verification = verify_spotify_action(
                                tool,
                                before_state,
                                after_state
                            )

                            verified = verification["verified"]

                            print(
                                f"Verification ({name}): "
                                f"{verification['message']}"
                            )

                                                # ======================================
                        # V7.14.2 - APPLICATION VERIFICATION
                        # ======================================

                        elif name in {
                            "open_edge",
                            "open_chrome",
                            "open_discord",
                            "open_vscode"
                        }:

                            verification = verify_application_action(
                                tool
                            )

                            verified = verification["verified"]

                            print(
                                f"Verification ({name}): "
                                f"{verification['message']}"
                            )
                            
                        elif name in track_tools:

                            print("Checking Spotify track change...")

                            verification = {
                                "status": "UNVERIFIED",
                                "verified": False,
                                "message": "Track change not confirmed."
                            }

                            # Spotify kan even nodig hebben
                            # om de nieuwe track te laden.
                            for attempt in range(3):

                                time.sleep(0.5)

                                after_state = get_system_state()

                                verification = verify_next_track(
                                    before_state,
                                    after_state
                                )

                                if verification["verified"]:
                                    break

                            verified = verification["verified"]

                            print(
                                f"Verification ({name}): "
                                f"{verification['message']}"
                            )

                        elif name == "open_spotify":

                            print("Checking if Spotify opened...")

                            verification = {
                                "status": "UNVERIFIED",
                                "verified": False,
                                "message": "Spotify launch not confirmed."
                            }

                            for attempt in range(5):

                                time.sleep(0.5)

                                after_state = get_system_state()

                                verification = verify_open_spotify(
                                    before_state,
                                    after_state
                                )

                                if verification["verified"]:
                                    break

                            verified = verification["verified"]

                            print(
                                f"Verification ({name}): "
                                f"{verification['message']}"
                            )


                        else:

                            print(
                                f"{name}: execution reported success, "
                                "but no independent verification is available."
                            )

                    status_result = determine_action_status(
                        execution_success,
                        verification
                    )

                    if status_result["status"] == "SUCCESS":
                        last_successful_action = name

                    success = status_result["status"] == "SUCCESS"
                    print(
                        f"[ACTION] {name}: "
                        f"{status_result['status']}"
                    )
                    print(f"Details: {status_result['message']}")
                    # Alleen geverifieerde acties zijn
                    # volledig bevestigd als succesvol.
                    success = execution_success and verified


                    volume_tools = {
                        "set_volume",
                        "lower_volume",
                        "raise_volume"
                    }

                    if execution_success:

                        if name in volume_tools:

                        # Lees het werkelijke volume opnieuw uit
                            after_state = get_system_state()

                            verification = verify_volume_action(
                                tool,
                                before_state,
                                after_state
                                )

                            verified = verification["verified"]

                            print(
                                f"Verification ({name}): "
                                f"{verification['message']}"
                            )

                    else:
                            # Voor andere tools hebben we nog geen
                            # afzonderlijke verificatie gebouwd.
                        print(
                            f"{name}: execution reported success, "
                            "but result not independently verified."
                        )

# Alleen een geverifieerde actie onthouden
                    if verified:
                        last_successful_action = name

                        success = execution_success and verified
                except Exception as error:
                    print(f"[TOOL ERROR] {name}: {error}")
                    status_result = {
                        "status": "FAILED",
                        "message": str(error)
                        }
                    success = False
                results.append({
                    "name": name,
                    "status": status_result["status"],
                    "message": status_result["message"]
                })
                try:
                    log_action(
                        name=name,
                        arguments=tool.get("arguments", {}),
                        status=status_result["status"],
                        message=status_result["message"]
                    )
                    print(f"[LOG] {name} saved to action history.")

                except Exception as error:
                    print(f"[LOG ERROR] {name}: {error}")

                if success:
                    last_successful_action = name

            for result in results:
                print(f"[ACTION] {result['name']}: {result['status']}")

            if any(result["status"] == "FAILED" for result in results):
                speak("One or more actions failed, sir.")

            elif any(result["status"] == "UNVERIFIED" for result in results):
                speak("One or more actions could not be verified, sir.")

            continue
        # 6. Regular chat for non-action questions only.
        if plan.get("intent") == "chat":
            chat_with_ollama(user_input)
        else:
            print("[ROUTER] Unexpected intent; no action taken")
            speak("I couldn't safely understand that request, sir.")


if __name__ == "__main__":
    main()
