# from TTSFuncs import TTS
from classes.TTSClass_Peripheral import TTS_Peripheral
import asyncio
from classes.Config import Config

async def main():
    print("IM HEREEEEEEEEEEEE")
    print("IM HEREEEEEEEEEEEE")
    print("IM HEREEEEEEEEEEEE")
    print("IM HEREEEEEEEEEEEE")
    print("IM HEREEEEEEEEEEEE")
    print("IM HEREEEEEEEEEEEE")
    print("IM HEREEEEEEEEEEEE")
    print("IM HEREEEEEEEEEEEE")
    print("IM HEREEEEEEEEEEEE")
    print("IM HEREEEEEEEEEEEE")
    print("IM HEREEEEEEEEEEEE")
    print("IM HEREEEEEEEEEEEE")
    print("IM HEREEEEEEEEEEEE")
    print("IM HEREEEEEEEEEEEE")
    print("IM HEREEEEEEEEEEEE")
    id = Config().get_key("DEVICE_CONFIGS", "device_id")
    port = Config().get_key("DEVICE_CONFIGS", "device_port")

    tts_client = TTS_Peripheral(id=id, port=port)
    await tts_client.server_func(periph_id=id, port=port)

asyncio.run(main())
# tts_client.play_test_audio()