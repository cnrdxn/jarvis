from classes.Config import Config
import pvporcupine
import pyaudio
import asyncio


class Listener:
    def __init__(self, on_detect_function) -> None:
        # the actual thing that listens
        self.handler = pvporcupine.create(
            access_key=Config().get_key("API_KEYS", "pico_labs"),
            keywords=['jarvis']
        )

        # the actual audio stream object
        self.audio = pyaudio.PyAudio()

        # for i in range(self.audio.get_device_count()):
        #     info = self.audio.get_device_info_by_index(i)
        #     print(f"#{i}: {info['name']} ({'input' if info['maxInputChannels'] > 0 else 'output'})")

        # establishing the stream
        self.stream = self.audio.open(
            format=pyaudio.paInt16,
            channels=1,
            rate=self.handler.sample_rate,
            input=True,
            input_device_index=10,
            frames_per_buffer=self.handler.frame_length
        )
        self.on_detect_function = on_detect_function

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
                print("Listening...")
                printed = True
            # read in one frame of audio in a background thread
            pcm_bytes = await loop.run_in_executor(
                None,
                lambda: self.stream.read(
                    self.handler.frame_length,
                    exception_on_overflow=False
                )
            )

            # not even a little clue
            pcm = [
                int.from_bytes(pcm_bytes[i:i+2], 'little', signed=True)
                for i in range(0, len(pcm_bytes), 2)
            ]

            if self.handler.process(pcm) >= 0:
                print("[DEBUG] Heard wake word!")
                await self.on_detect_function()
                print()
                print()
                printed = False
    
    # im like 99% sure this is never gonna get hit
    def cleanup(self):
        self.stream.stop_stream()
        self.stream.close()
        self.audio.terminate()
        self.handler.delete()