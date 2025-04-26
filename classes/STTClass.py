import asyncio
import numpy as np
from faster_whisper import WhisperModel
import webrtcvad
import sounddevice as sd
import time

class STT:
    def __init__(self, device_index, model_size="base"):
        self.device_index = device_index
        self.sample_rate = 16000
        self.chunk_duration = 0.03 # this is in seconds, 0.3 required by webrtcvad
        self.chunk_size = int(self.sample_rate * self.chunk_duration)
        self.block_size = 1024

        self.buffer = []
        self.model = WhisperModel(model_size, compute_type="int8", device="cpu")
        self.vad = webrtcvad.Vad(2) # 2 is aggressiveness (higher = stricter)
        self.last_transcribe_time = time.time()
        self.transcribe_interval = 1.5  # seconds between partial transcriptions


    async def listen(self):
        loop = asyncio.get_event_loop()
        stream = sd.InputStream(
            samplerate=self.sample_rate,
            channels=1,
            dtype="int16",
            blocksize=self.block_size, # how much audio before calling callback
            device=self.device_index,
            callback=self._callback
        )

        print("STT LISTERNING")
        with stream:
            while True:
                await asyncio.sleep(0.1)

                # if still talking and enough time has passed, transcribe the audio
                if self.buffer and (time.time() - self.last_transcribe_time > self.transcribe_interval):
                    audio = np.concatenate(self.buffer) # build all the audio
                    self.buffer.clear()
                    text = await loop.run_in_executor(None, self._transcribe, audio)
                    if text.strip():
                        print(f"[STT PARTIAL] {text}")
                    self.last_transcribe_time = time.time()

    def _callback(self, indata, frames, time_info, status):
        audio = indata[:, 0].tobytes()

        for i in range(0, len(audio), 960):  # 960 bytes = 480 samples
            frame = audio[i:i+960]
            if len(frame) < 960:
                break

            if self.vad.is_speech(frame, sample_rate=self.sample_rate):
                self.buffer.append(np.frombuffer(frame, dtype=np.int16).astype(np.float32) / 32768)
            else:
                # Optional: could buffer a little silence to smooth things out
                pass

    def _transcribe(self, audio):
        segments, _ = self.model.transcribe(audio, language="en", beam_size=1)
        return " ".join([seg.text for seg in segments])