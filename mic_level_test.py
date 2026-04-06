import pyaudio
import numpy as np
import time

RATE = 44100
CHUNK = 4096
DEVICE_INDEX = 1   # Realtek Mic Array

p = pyaudio.PyAudio()

stream = p.open(
    format=pyaudio.paInt16,
    channels=1,
    rate=RATE,
    input=True,
    input_device_index=DEVICE_INDEX,
    frames_per_buffer=CHUNK,
)

print("🎤 Speak into the microphone (Ctrl+C to stop)")
print("If numbers stay near 0 → mic not reaching Python")

try:
    while True:
        data = stream.read(CHUNK, exception_on_overflow=False)
        audio = np.frombuffer(data, dtype=np.int16)
        rms = np.sqrt(np.mean(audio.astype(np.float32) ** 2))
        print(f"RMS level: {int(rms)}")
        time.sleep(0.2)
except KeyboardInterrupt:
    pass

stream.stop_stream()
stream.close()
p.terminate()

