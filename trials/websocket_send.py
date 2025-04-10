import asyncio
from websockets import connect

async def chat():
    async with connect('ws://10.0.0.233:8001') as websocket:
        while True:
            message = input("nope: ")
            await websocket.send(message)
            response = await websocket.recv()
            print(f"received this bach: ${response}")

if __name__ == "__main__":
    asyncio.run(chat())
