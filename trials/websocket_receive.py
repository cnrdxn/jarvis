import asyncio
from websockets.asyncio.server import serve

async def handler(websocket):
    while True:
        message = await websocket.recv()
        print(message)
        message_back = input("whaddya wanna say back: ")
        await websocket.send(message_back)

async def server_func():
    async with serve(handler, "", 8001, ping_interval=5, ping_timeout=30) as server:
        await server.serve_forever()

if __name__ == "__main__":
    print("theoretically im running...")
    asyncio.run(server_func())