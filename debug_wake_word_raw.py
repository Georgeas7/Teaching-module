import json
import pyaudio
from vosk import Model, KaldiRecognizer

MODEL_PATH = "./models/vosk-model-small-en-us-0.15"
RATE = 44100
CHUNK = 4096
DEVICE_INDEX = 1   # Realtek mic (confirmed earlier)

print("🔄 Loading Vosk model...")
model = Model(MODEL_PATH)
recognizer = KaldiRecognizer(model, RATE)
recognizer.SetWords(True)

p = pyaudio.PyAudio()

stream = p.open(
    format=pyaudio.paInt16,
    channels=1,
    rate=RATE,
    input=True,
    input_device_index=DEVICE_INDEX,
    frames_per_buffer=CHUNK,
)

print("\n🎤 Listening...")
print("Say: 'hey teacher'")
print("Press Ctrl+C to stop\n")

buffer = ""

try:
    while True:
        data = stream.read(CHUNK, exception_on_overflow=False)

        if recognizer.AcceptWaveform(data):
            result = json.loads(recognizer.Result())
            text = result.get("text", "")
            if text:
                print(f"🟢 FINAL: {text}")
                buffer += " " + text
        else:
            partial = json.loads(recognizer.PartialResult())
            text = partial.get("partial", "")
            if text:
                print(f"🟡 PARTIAL: {text}")
                buffer += " " + text

        # keep rolling buffer short
        buffer = buffer.lower()[-80:]

        if "hey teacher" in buffer:
            print("\n🎯 WAKE WORD DETECTED (RAW MODEL) 🎯\n")
            buffer = ""

except KeyboardInterrupt:
    print("\n🛑 Stopping...")

stream.stop_stream()
stream.close()
p.terminate()
