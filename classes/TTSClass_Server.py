import threading
import queue
from elevenlabs import ElevenLabs, stream
import random
from websockets import connect, ConnectionClosedError
import asyncio
from enum import Enum

from classes.Config import Config

class Status(Enum):
    DOWN = False
    UP = True

class Peripheral:
    def __init__(self, name, ip, port):
        self.ip = ip
        self.name = name
        self.port = port
        self.websocket = None
        self.status = Status.DOWN

    async def establish_websocket(self):
        self.websocket = await connect(
            f"ws://{self.ip}:{self.port}",
            ping_interval=45,
            ping_timeout=15
        )
        print(f"[DEBUG]: connected to websocket for zone {self.name}")

    async def ping_websocket(self):
        try:
            pong_waiter = await self.websocket.ping()
            await asyncio.wait_for(pong_waiter, timeout = 2)
            return True
        except Exception:
            return False

    async def try_connecting_to_zone(self):
        wait = 1
        for i in range(4):
            try:
                await self.establish_websocket()
                self.status = Status.UP
                return

            except ConnectionClosedError as e:
                print(f"[WARN]: Disconnected - {e}")
            except Exception as e:
                print(f"[ERROR]: {e}")

            print(f"[INFO]: Reconnecting in {wait:.2f}s...")
            await asyncio.sleep(wait)
            wait = min(wait * 2, 60)  # cap backoff at 60s

        raise ConnectionError(f"could not connect to zone \"{self.name}\" at {self.ip}")

    async def close_websocket(self):
        if self.websocket is not None:
            await self.websocket.close()
            print("[DEBUG]: WebSocket closed cleanly.")

class Zones(Enum):
    KITCHEN = Peripheral(ip="10.0.0.98", name="kitchen", port=8001)
    # BEDROOM = Peripheral("bedroom", "10.0.0.99", 8001)
    # OFFICE = Peripheral("office", "10.0.0.100", 8001)
    # LIVING_ROOM = Peripheral("living_room", "10.0.0.101", 8001)

def get_peripheral_by_name(name: str):
        try:
            return Zones[name.upper()].value
        except KeyError:
            raise ValueError(f"No peripheral found for name: {name}")

class TTS_Server:
    def __init__(self) -> None:
        pass

    async def establish_all_zone_connections(self):
        for zone_id in Zones:
            try:
                await zone_id.value.try_connecting_to_zone()
            except Exception as e:
                print(f"ERROR: {e}. Perhaps speaker is offline?")

    async def health_check(self):
        for zone_id in Zones:
            zone = zone_id.value
            if zone.status == Status.DOWN:
                print("NIGHTMARE NIGHTMARE NIGHTMARE")
            try:
                await zone.try_connecting_to_zone()
                zone.status = Status.UP
                print(f"[INFO]: zone \"{zone.name}\" at {zone.ip} connected!")
            except Exception as e:
                print(f"ERROR: {e}. Perhaps speaker is offline?")
                zone.status = Status.DOWN

    async def close_all_zone_connections(self):
        for zone_id in Zones:
            await zone_id.value.close_websocket()

    async def stream_to_speaker(self, zone_name, sentence):
        targeted_zone = get_peripheral_by_name(zone_name)
        if targeted_zone.status:
            await targeted_zone.websocket.send(sentence)

    # async def health_check(self):
    #     for zone_id in Zones:
    #         try:
    #             await zone_id.value.ping_websocket
            
