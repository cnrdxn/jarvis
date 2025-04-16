import threading
import queue
from elevenlabs import ElevenLabs, stream
import random
from websockets import connect, ConnectionClosedError
import asyncio

from classes.Config import Config

class TTS_Server:
    def __init__(self) -> None:
        self.websocket = None
        self.speaker_ip = Config().get_key("PERIPHERALS_CONFIG", "speaker_ip")
        print(self.speaker_ip)

    async def establish_websocket(self):
        self.websocket = await connect(
            f"ws://{self.speaker_ip}:8001",
            ping_interval=45,
            ping_timeout=15
        )
        print("[DEBUG]: connected to websocket")

    async def try_connecting_to_speaker(self):
        wait = 1
        for i in range(5):
            try:
                await self.establish_websocket()
                return

            except ConnectionClosedError as e:
                print(f"[WARN]: Disconnected - {e}")
            except Exception as e:
                print(f"[ERROR]: {e}")

            print(f"[INFO]: Reconnecting in {wait:.2f}s...")
            await asyncio.sleep(wait)
            wait = min(wait * 2, 60)  # cap backoff at 60s

        print("[ERROR]: attempted 5 reconnects, perhaps speaker is down?")

    async def close_websocket(self):
        if self.websocket is not None:
            await self.websocket.close()
            print("[DEBUG]: WebSocket closed cleanly.")

    async def stream_to_speaker(self, sentence):
        await self.websocket.send(sentence)