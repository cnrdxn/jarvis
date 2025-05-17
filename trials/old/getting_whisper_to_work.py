from faster_whisper import WhisperModel
import numpy as np

model = WhisperModel("base", device="cuda", compute_type="float16")
print("Loaded model!")

# create a dummy 1-second 16kHz float32 array
dummy_audio = np.random.randn(16000).astype(np.float32) * 0.01

segments, info = model.transcribe(dummy_audio, language="en")
for seg in segments:
    print(seg.text)