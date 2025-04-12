# from TTSFuncs import TTS
from classes.TTSClass import TTS

tts_client = TTS()
print("established the client")
tts_client.play_specified_audio("meep")
# print(f"this is me doing other logic: {1+1}")
# tts_client.play_specified_audio("I take it back, i made a mistake.")
# print(f"this is me doing other logic: {2+1}")
# tts_client.play_specified_audio("it actually departs from Heathrow.")
tts_client.wait_until_done()
print("done")
# tts_client.play_test_audio()