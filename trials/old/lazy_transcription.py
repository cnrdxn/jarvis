import asyncio
from classes.STTClass import STT  

async def main():
    stt = STT(device_index=0, model_size="base")  # Adjust device index if needed
    blurb = await stt.receive()
    print(f"final thing: {blurb}")

if __name__ == "__main__":
    asyncio.run(main())