import threading
import queue
from elevenlabs import ElevenLabs, stream
from websockets import connect
import asyncio
from websockets.asyncio.server import serve

from classes.Config import Config

def peripheral_print(peripheral: "TTS_Peripheral", text):
    print(f"[DEBUG (peripheral #{peripheral.id}, port #{peripheral.port}): {text}", flush=True)

class TTS_Peripheral:
    def __init__(self, id, port) -> None:
        self.id = id
        self.port = port
        # elevenlabs stuff
        self.client = ElevenLabs(
            api_key=Config().get_key("API_KEYS", "eleven_labs_tts"),
        )
        self.voice = "onwK4e9ZLuTAKqWW03F9" # daniel
        self.model_id = "eleven_flash_v2_5" # speedy (cheaper)

        # async stuff (so i can constantly throw stuff at the API)
        self.queue = queue.Queue() # queue of stuff to speak (will be strings)
        self.worker_thread = threading.Thread(target=self._process_queue) # start up another thread that launches the 
                                                                          # function "_process_queue" that processes 
                                                                          # the queue
        self.worker_thread.daemon = True # if the whole program is killed, die too
        self.worker_thread.start()

        self.server = None

    ### Websocket Stuff
    async def handler(self, websocket):
        # same thing as a "while True: .recv()" but more graceful
        async for text in websocket:
            peripheral_print(self, f"received: {text}")
            if text.strip() == "__END_OF_TRANSMISSION__":
                peripheral_print(self, "received END")
                self.wait_until_done()
                continue
            # print(text, end="")
            self.queue.put(text)

    async def server_func(self, periph_id, port):
        async with serve(self.handler, "", port, ping_interval=30, ping_timeout=60) as self.server:
            peripheral_print(self, f"server running on port {port} and on peripheral {periph_id}...")
            await self.server.serve_forever()

    
    ### TTS (Elevenlabs) Stuff
    def play_specified_audio(self, text_to_speak: str):
        self.queue.put(text_to_speak)

    def _process_queue(self):
        while True:
            current_text = self.queue.get()
            print("found text!!!!", flush=True)
            if current_text is None:
                break # allows clean shutdown
            # stream the audio
            audio_stream = self.client.text_to_speech.convert_as_stream(
                text = current_text,
                voice_id = self.voice,
                model_id = "eleven_flash_v2_5"
            )
            stream(audio_stream)
            self.queue.task_done()

    def play_test_audio(self):
        audio_stream = self.client.text_to_speech.convert_as_stream(
            text = "Your flight to London is scheduled to depart at 11:00 PM, sir. I've sent the itinerary to your phone.",
            voice_id = "onwK4e9ZLuTAKqWW03F9",
            model_id = "eleven_flash_v2_5",
            voice_settings = {
                "stability": 0.66,
                "similarity_boost": 0.64,
                "use_speaker_boost": True,
                "speed": 1.10   # <--- 1.0 is normal speed, 1.2 is 20% faster, 0.8 is slower
            }
        )

        stream(audio_stream)

    def wait_until_done(self):
        self.queue.join()



    