import os
from pathlib import Path

from dotenv import load_dotenv
from elevenlabs.client import ElevenLabs

load_dotenv()

voice_id = "G7ILShrCNLfmS0A37SXS"

client = ElevenLabs(
    api_key=os.environ["ELEVENLABS_API_KEY"]
)

audio = client.text_to_speech.convert(
    voice_id=voice_id,
    text=(
        "Good evening, sir. JARVIS is online. "
        "All systems are operational."
    ),
    model_id="eleven_multilingual_v2",
    output_format="mp3_44100_128"
)

output = Path("jarvis_voice_test.mp3")

with output.open("wb") as file:
    for chunk in audio:
        file.write(chunk)

print(f"Voice test saved: {output}")