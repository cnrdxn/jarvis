import asyncio
from websockets import connect

async def chat():
    async with connect('ws://10.0.0.233:8001') as websocket:
        while True:
            message = input("whaddya wanna say: ")
            await websocket.send(message)
            response = await websocket.recv()
            print(f"received this back: ${response}")

if __name__ == "__main__":
    asyncio.run(chat())
