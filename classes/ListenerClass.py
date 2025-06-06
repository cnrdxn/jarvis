from classes.Config import Config
import pvporcupine
import pyaudio
import asyncio
import pyudev
import numpy as np
from scipy.signal import resample_poly

class Listener:
    def __init__(self, on_detect_function, pid, vid) -> None:
        # the actual thing that listens
        self.handler = pvporcupine.create(
            access_key=Config().get_key("API_KEYS", "pico_labs"),
            keywords=['jarvis']
        )

        # the actual audio stream object
        self.audio = pyaudio.PyAudio()
        self.input_sample_rate = 48000
        self.input_frame_length = int(self.handler.frame_length * self.input_sample_rate / 16000)

        # find the index and print
        self.device_index = self._find_input_device(vid, pid)
        print(f"[LISTENER] found device index at {self.device_index}")

        # for i in range(self.audio.get_device_count()):
        #     info = self.audio.get_device_info_by_index(i)
        #     print(f"#{i}: {info['name']} ({'input' if info['maxInputChannels'] > 0 else 'output'})")

        # establishing the stream
        self.stream = self.audio.open(
            format=pyaudio.paInt16,
            channels=1,
            rate=self.input_sample_rate,
            input=True,
            input_device_index=self.device_index,
            frames_per_buffer=self.input_frame_length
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
        # call the function. on completion of the function, wait 10 
        # seconds for an input. if none is given, wipe the go back 
        # history and return to to listening.
        # if given, dive right into the same conversation.
        pass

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
                lambda: self.stream.read(
                    self.input_frame_length,
                    exception_on_overflow=False
                )
            )

            # Convert bytes to int16 NumPy array
            pcm_np = np.frombuffer(pcm_bytes, dtype=np.int16)

            # Resample from self.input_sample_rate Hz → 16000 Hz
            resampled = resample_poly(pcm_np, up=1, down=3).astype(np.int16)

            # Convert to list for Porcupine
            pcm = resampled.tolist()

            if self.handler.process(pcm) >= 0:
                print("[LISTENER] Heard wake word!")

                # stop and close mic stream to release the device
                self.stream.stop_stream()
                self.stream.close()

                await self.on_detect_function()

                # re-open the stream after transcription
                self.stream = self.audio.open(
                    format=pyaudio.paInt16,
                    channels=1,
                    rate=self.input_sample_rate,
                    input=True,
                    input_device_index=self.device_index,
                    frames_per_buffer=self.input_frame_length
                )
                print()
                print()
                printed = False
    
    # im like 99% sure this is never gonna get hit
    def cleanup(self):
        self.stream.stop_stream()
        self.stream.close()
        self.audio.terminate()
        self.handler.delete()