import asyncio
from classes.STTClass import STT  
from classes.ListenerClass import Listener

async def main():
    stt = STT(device_index=4, model_size="base")  # Adjust device index if needed
    await stt.listen()

if __name__ == "__main__":
    asyncio.run(main())