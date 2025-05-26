from classes.Config import Config
import pyaudio
import asyncio
import pyudev
from openwakeword.model import Model # CHANGED
import openwakeword

class Listener:
    def __init__(self, on_detect_function, pid, vid) -> None:
        openwakeword.utils.download_models()
        # the actual thing that listens
        self.handler = Model(
            wakeword_models=["hey jarvis"]  # CHANGED here
        )
        print("model loaded:", self.handler.model_names)

        self.handler.enable_sensitivity_adjustment = True  # CHANGED
        self.handler.set_sensitivity("hey jarvis", 0.5)         # CHANGED

        # the actual audio stream object
        self.audio = pyaudio.PyAudio()

        # find the index and print
        self.device_index = self._find_input_device(pid, vid)
        print(f"[LISTENER] found device index at {self.device_index}")

        # establishing the stream
        self.stream = self.audio.open(
            format=pyaudio.paInt16,
            channels=1,
            rate=16000,  # CHANGED: openwakeword expects 16kHz input
            input=True,
            input_device_index=self.device_index,
            frames_per_buffer=512  # CHANGED: default buffer size for openwakeword
        )
        self.on_detect_function = on_detect_function

    def _find_input_device(self, vid_hex: str, pid_hex: str) -> int:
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

    async def listener_loop(self):
        pass

    async def listen(self):
        loop = asyncio.get_running_loop()
        printed = False

        while True:
            if not printed:
                print("[LISTENER] Listening...")
                printed = True

            pcm_bytes = await loop.run_in_executor(
                None,
                lambda: self.stream.read(512, exception_on_overflow=False)  # CHANGED
            )

            # convert bytes to float32 PCM between -1 and 1 as required by openwakeword
            pcm = [
                int.from_bytes(pcm_bytes[i:i+2], 'little', signed=True) / 32768.0
                for i in range(0, len(pcm_bytes), 2)
            ]  # CHANGED

            result = self.handler.predict(pcm)  # CHANGED

            if result.get("jarvis", 0) > 0.5:  # CHANGED
                print("[LISTENER] Heard wake word!")

                self.stream.stop_stream()
                self.stream.close()

                await self.on_detect_function()

                self.stream = self.audio.open(
                    format=pyaudio.paInt16,
                    channels=1,
                    rate=16000,  # CHANGED
                    input=True,
                    input_device_index=self.device_index,
                    frames_per_buffer=512  # CHANGED
                )
                print()
                print()
                printed = False

    def cleanup(self):
        self.stream.stop_stream()
        self.stream.close()
        self.audio.terminate()
        self.handler = None  # CHANGED