# from TTSFuncs import TTS
from classes.TTSClass_Peripheral import TTS_Peripheral
import asyncio

async def main():
    id = "0001"
    port = 8001

    tts_client = TTS_Peripheral(id=id, port=port)
    await tts_client.server_func(periph_id=id, port=port)

asyncio.run(main())
# tts_client.play_test_audio()