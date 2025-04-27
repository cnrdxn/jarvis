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
        self.model = WhisperModel(model_size, compute_type="float16", device="cuda")
        self.vad = webrtcvad.Vad(3) # 2 is aggressiveness (higher = stricter)
        self.last_transcribe_time = time.time()
        self.last_frame_time = time.time()
        self.frame_timeout = 5
        self.transcribe_interval = 1.0  # seconds between partial transcriptions

    def _validate_device_before_stream(self):
        try:
            # Try opening a test stream
            test_stream = sd.InputStream(
                samplerate=self.sample_rate,
                channels=1,
                dtype="int16",
                blocksize=self.block_size,
                device=self.device_index,
            )
            print("Starting stream...")
            test_stream.start()
            print("stopped stream")
            test_stream.stop()
            print("closed stream")
            test_stream.close()
            print("[STT] Device validation successful.")
            return True
        except Exception as e:
            print(f"[STT] Device validation failed: {e}")
            return False

    async def listen(self):
        loop = asyncio.get_event_loop()

        # check to see if anythings connected at all
        try:
            device_info = sd.query_devices(self.device_index)
            if device_info['max_input_channels'] < 1:
                print(f"[STT] Error: Device index {self.device_index} is not an input device.")
                return
        except Exception as e:
            print(f"[STT] Error querying device index {self.device_index}: {e}")
            return

        if not self._validate_device_before_stream():
            print("[STT] Exiting due to invalid device.")
            return

        stream = sd.InputStream(
            samplerate=self.sample_rate,
            channels=1,
            dtype="int16",
            blocksize=self.block_size, # how much audio before calling callback
            device=self.device_index,
            callback=self._callback
        )

        print("STT listening...")
        with stream:
            while True:
                if time.time() - self.last_frame_time > self.frame_timeout:
                    print("[STT] No frames received for 5 seconds. Assuming device is disconnected. Exiting.")
                    break
                await asyncio.sleep(0.1)

                # if still talking and enough time has passed, transcribe the audio
                if self.buffer and (time.time() - self.last_transcribe_time > self.transcribe_interval):
                    audio = np.concatenate(self.buffer) # build all the audio

                    # print(f"[DEBUG] Audio samples collected: {len(audio)}")  # <<<<<< Add this

                    if len(audio) < 8000:  # less than 0.5 seconds? skip
                        continue

                    self.buffer.clear()

                    text = await loop.run_in_executor(None, self._transcribe, audio)
                    if text.strip():
                        print(f"[STT PARTIAL] {text}")
                    self.last_transcribe_time = time.time()

    def _callback(self, indata, frames, time_info, status):
        self.last_frame_time = time.time()  # <<< Update every time we get audio
        audio = indata[:, 0].tobytes()

        if status:
            print(f"[STT] Audio stream status warning: {status}")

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
        segments, _ = self.model.transcribe(audio, language="en", beam_size=5)
        return " ".join([seg.text for seg in segments])