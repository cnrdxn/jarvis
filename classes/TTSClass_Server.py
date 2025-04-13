import threading
import queue
from elevenlabs import ElevenLabs, stream
from websockets import connect
import asyncio

from classes.Config import Config

class TTS_Server:
    def __init__(self) -> None:
        self.websocket = None

    async def establish_websocket(self):
        self.websocket = await connect('ws://10.0.0.169:8001')
        print("[DEBUG]: connected to websocket")

    async def close_websocket(self):
        if self.websocket is not None:
            await self.websocket.close()
            print("[DEBUG]: WebSocket closed cleanly.")

    async def stream_to_speaker(self, sentence):
        await self.websocket.send(sentence)
        await self.websocket.send("END")