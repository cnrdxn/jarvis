# from TTSFuncs import TTS
from classes.TTSClass_Peripheral import TTS_Peripheral
import asyncio

async def main():
    tts_client = TTS_Peripheral()
    await tts_client.server_func(port=8001, periph_id="0001")

asyncio.run(main())
# tts_client.play_test_audio()