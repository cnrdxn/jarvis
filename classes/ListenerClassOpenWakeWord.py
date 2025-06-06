from classes.Config import Config
import pyaudio
import asyncio
import pyudev
from openwakeword.model import Model  # ✅ Added
import numpy as np 

class Listener:
    def __init__(self, on_detect_function, pid, vid) -> None:
        # establish a listener
        self.handler = Model(vad_threshold=0.5)
        self.sample_rate = 16000
        self.frame_length = 1280 # 80ms of audio at 16kHz

        # Setup
        self.patience = {"hey_jarvis": 3}
        self.threshold = {"hey_jarvis": 0.7}

        # the actual audio stream object
        self.audio = pyaudio.PyAudio()

        # find the index and print
        self.device_index = self._find_input_device(pid, vid)
        print(f"[LISTENER] found device index at {self.device_index}")

        # for i in range(self.audio.get_device_count()):
        #     info = self.audio.get_device_info_by_index(i)
        #     print(f"#{i}: {info['name']} ({'input' if info['maxInputChannels'] > 0 else 'output'})")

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

    def _find_input_device(self, pid_hex: str, vid_hex: str) -> int:
        ctx = pyudev.Context()
        for device in ctx.list_devices(subsystem='sound'):
            if "card" not in device.sys_name:
                continue
            parent = device.find_parent('usb', 'usb_device')
            if not parent:
                continue
            vid = parent.attributes.get("idVendor")
            pid = parent.attributes.get("idProduct")
            if vid and pid and vid.decode() == vid_hex and pid.decode() == pid_hex:
                card_index = int(device.sys_name.replace("card", ""))
                # Map to PyAudio index
                for i in range(self.audio.get_device_count()):
                    info = self.audio.get_device_info_by_index(i)
                    if info.get("hostApi") == 0 and info.get("maxInputChannels") > 0:
                        if f"hw:{card_index}" in info.get("name", ""):
                            return i
                raise RuntimeError(f"Found matching ALSA card {card_index}, but couldn't match it to a PyAudio device.")
        raise RuntimeError(f"No audio input device found with VID:PID {vid_hex}:{pid_hex}")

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

                self.stream.stop_stream()
                self.stream.close()

                # clear prediction history to prevent retriggering
                self.handler.reset()
                if hasattr(self.handler, "vad"):
                    self.handler.vad.prediction_buffer.clear()

                await self.on_detect_function()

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