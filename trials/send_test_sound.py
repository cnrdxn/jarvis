# from TTSFuncs import TTS
from classes.TTSClass_Server import TTS_Server
import asyncio

async def main():
    tts_client = TTS_Server()
    await tts_client.establish_websocket()
    await tts_client.stream_to_speaker("hello there sir, you have a flight at 6:30 PM today.")
    await tts_client.stream_to_speaker("and you have another one tomorrow")
    await tts_client.stream_to_speaker("and another one after that")
    await tts_client.close_websocket()

asyncio.run(main())
# tts_client.play_test_audio()