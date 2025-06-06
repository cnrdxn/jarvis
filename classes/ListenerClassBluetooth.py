from classes.Config import Config
import pvporcupine
import pyaudio
import asyncio
import subprocess
import re
import numpy as np

class Listener:
    def __init__(self, on_detect_function, mac_address: str) -> None:
        # the actual thing that listens
        self.handler = pvporcupine.create(
            access_key=Config().get_key("API_KEYS", "pico_labs"),
            keywords=['jarvis']
        )

        # the actual audio stream object
        self.audio = pyaudio.PyAudio()
        self.input_sample_rate = 16000
        self.input_frame_length = self.handler.frame_length

        # find the bluetooth device index
        print(f"[LISTENER] eventually I will search for devices and, when I do, ill liik for the device with the mac address {mac_address}")
        self.device_index = self._find_pulse_audio()
        print(f"[LISTENER] found bluetooth device index at {self.device_index}")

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

    def _find_pulse_audio(self: str) -> int:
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

            # Convert to list for Porcupine (no resampling needed at 16000 Hz)
            pcm = pcm_np.tolist()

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