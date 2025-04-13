# from TTSFuncs import TTS
from classes.TTSClass_Peripheral import TTS_Peripheral
import asyncio

async def main():
    tts_client = TTS_Peripheral()
    tts_client.start_server()

asyncio.run(main())
# tts_client.play_test_audio()