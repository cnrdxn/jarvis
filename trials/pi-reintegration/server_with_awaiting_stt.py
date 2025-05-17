from classes.STTClassWebsockets import STTServer
from classes.ListenerClass import Listener
import asyncio
import argparse

# parser = argparse.ArgumentParser()
# parser.add_argument("--client-name", type=str, required=True)
# args = parser.parse_args()

# client_name = args.client_name

async def main():
    # establish auditory things
    stt = STTServer() 
    await stt.listen_for_audio_and_return_text()

if __name__ == "__main__":
    asyncio.run(main())