
import numpy as np
import sounddevice as sd

from openwakeword.model import Model

wake_model = Model(
    wakeword_models=["hey_jarvis"],
    inference_framework="onnx"
)

print("Wake-worddetectie gestart.")
print("Zeg: Hey Jarvis")
print("Druk op Ctrl+C om te stoppen.\n")

sample_rate = 16000
chunk_size = 1280
threshold = 0.5

try:
    with sd.InputStream(
        samplerate=sample_rate,
        channels=1,
        dtype="int16",
        blocksize=chunk_size
    ) as stream:

        while True:
            audio, overflowed = stream.read(chunk_size)

            if overflowed:
                continue

            samples = audio.flatten().astype(np.int16)

            predictions = wake_model.predict(samples)

            if any(
                score >= threshold
                for score in predictions.values()
            ):
                print("JARVIS ACTIVATED!")
                wake_model.reset()

except KeyboardInterrupt:
    print("\nWake-worddetectie gestopt.")
