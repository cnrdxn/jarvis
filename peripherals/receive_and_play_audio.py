import asyncio
from websockets.asyncio.server import serve

async def handler(websocket):

    # same thing as a "while True: .recv()" but more graceful
    async for audio in websocket:
        if audio == "END":
            print("received end, but staying alive")
            continue
        print("receive", end=" ")

async def server_func():
    async with serve(handler, "", 8001, ping_interval=5, ping_timeout=30) as server:
        await server.serve_forever()

if __name__ == "__main__":
    print("theoretically im running...")
    asyncio.run(server_func())