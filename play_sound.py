# from TTSFuncs import TTS
import os
import requests
import subprocess
from elevenlabs import ElevenLabs, stream
from Config import Config
from TTSFuncs import TTS

tts_client = TTS()
tts_client.play_specified_audio("Your flight to London is scheduled to depart at 11:00 PM, sir. It's being flown asynchronously. I've sent the itinerary to your phone.")
print(f"this is me doing other logic: {1+1}")
tts_client.play_specified_audio("I take it back, i made a mistake.")
print(f"this is me doing other logic: {2+1}")
tts_client.play_specified_audio("it actually departs from Heathrow.")
tts_client.queue.join() # gotta wait until the thread guy is done

# client = ElevenLabs(
#     api_key=Config().get_key("API_KEYS", "eleven_labs_tts"),
# )

# audio_stream = client.text_to_speech.convert_as_stream(
#     text="Your flight to London is scheduled to depart at 11:00 PM, sir. I've sent the itinerary to your phone.",
#     voice_id="onwK4e9ZLuTAKqWW03F9",
#     model_id="eleven_flash_v2_5"
# )

# stream(audio_stream)