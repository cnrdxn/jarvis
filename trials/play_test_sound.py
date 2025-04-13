# from TTSFuncs import TTS
from classes.TTSClass import TTS
import asyncio

async def main():
    tts_client = TTS()
    await tts_client.establish_websocket()
    print("established the client")
    tts_client.play_specified_audio("hello there sir")
    tts_client.wait_until_done()
    print("done")
    while True:
        continue
    await tts_client.close_websocket()

asyncio.run(main())
# tts_client.play_test_audio()