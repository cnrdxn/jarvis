from classes.Config import Config
import pyaudio
import asyncio
from openwakeword.model import Model
import numpy as np 

class Listener:
    def __init__(self, on_detect_function, mac_address: str) -> None:
        # establish a listener with OpenWakeWord
        self.handler = Model(vad_threshold=0.5)
        self.sample_rate = 16000
        self.frame_length = 1280 # 80ms of audio at 16kHz

        # Setup
        self.patience = {"hey_jarvis": 3}
        self.threshold = {"hey_jarvis": 0.7}

        # the actual audio stream object
        self.audio = pyaudio.PyAudio()

        # find the bluetooth device using PulseAudio
        print(f"[LISTENER] searching for Bluetooth device with MAC address {mac_address}")
        self.device_index = self._find_pulse_audio()
        print(f"[LISTENER] found pulse device index at {self.device_index}")

        # establishing the stream
        self.stream = self.audio.open(
            format=pyaudio.paInt16,
            channels=1,
            rate=self.sample_rate,
            input=True,
            input_device_index=self.device_index,
            frames_per_buffer=self.frame_length
        )
        self.on_detect_function = on_detect_function

    def _find_pulse_audio(self) -> int:
        for i in range(self.audio.get_device_count()):
            print(i, self.audio.get_device_info_by_index(i)["name"])
        
        # Search through PyAudio devices for PulseAudio devices
        for i in range(self.audio.get_device_count()):
            info = self.audio.get_device_info_by_index(i)
            device_name = info.get("name", "").upper()
            
            # Check if this is an input device with channels and is PulseAudio
            if info.get("maxInputChannels", 0) > 0 and "PULSE" in device_name:
                return i
        
        raise RuntimeError(f"No PulseAudio input device found")

    async def listen(self):
        loop = asyncio.get_running_loop()
        printed = False

        while True:
            if not printed:
                print("[LISTENER] Listening...")
                printed = True
            # read in one frame of audio in a background thread
            pcm_bytes = await loop.run_in_executor(
                None,
                lambda: self.stream.read(self.frame_length, exception_on_overflow=False)
            )

            # convert to numpy int16 array
            pcm_np = np.frombuffer(pcm_bytes, dtype=np.int16)

            # predict using OpenWakeWord
            prediction = self.handler.predict(pcm_np, patience=self.patience, threshold=self.threshold)
            if prediction.get("hey_jarvis", 0.0) > 0.9:  # Threshold can be tuned
                print("[LISTENER] Heard wake word!")

                # stop and close mic stream to release the device
                self.stream.stop_stream()
                self.stream.close()

                # clear prediction history to prevent retriggering
                self.handler.reset()
                if hasattr(self.handler, "vad"):
                    self.handler.vad.prediction_buffer.clear()

                await self.on_detect_function()

                # re-open the stream after transcription
                self.stream = self.audio.open(
                    format=pyaudio.paInt16,
                    channels=1,
                    rate=self.sample_rate,
                    input=True,
                    input_device_index=self.device_index,
                    frames_per_buffer=self.frame_length
                )
                # clear prediction history to prevent retriggering
                self.handler.reset()
                if hasattr(self.handler, "vad"):
                    self.handler.vad.prediction_buffer.clear()
                print()
                print()
                printed = False
    
    # im like 99% sure this is never gonna get hit
    def cleanup(self):
        self.stream.stop_stream()
        self.stream.close()
        self.audio.terminate()