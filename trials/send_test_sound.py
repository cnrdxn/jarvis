# from TTSFuncs import TTS
from classes.TTSClass_Server import TTS_Server
import asyncio

async def main():
    tts_client = TTS_Server()
    await tts_client.establish_websocket()
    print("established the client")
    tts_client.play_specified_audio("hello there sir, you have a flight at 6:30 PM today.")
    tts_client.wait_until_done()
    print("done")
    await tts_client.close_websocket()

asyncio.run(main())
# tts_client.play_test_audio()