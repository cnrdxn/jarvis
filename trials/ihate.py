from classes.Config import Config
import pvporcupine
import pyaudio
import asyncio
import pyudev
import numpy as np
from scipy.signal import resample
from transformers import utils
import logging
import asyncio
import websockets
import json
import argparse

logging.getLogger("accelerate").setLevel(logging.WARNING)
logging.getLogger("transformers").setLevel(logging.WARNING)
logging.getLogger("ENV").setLevel(logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)
utils.logging.set_verbosity_error()

audio = pyaudio.PyAudio()

# List all devices properly
for i in range(audio.get_device_count()):
    info = audio.get_device_info_by_index(i)
    print(f"{i}: {info['name']} (defaultSampleRate: {info['defaultSampleRate']})")
# handler = pvporcupine.create(
#     access_key=Config().get_key("API_KEYS", "pico_labs"),
#     keywords=['jarvis']
# )

# stream = audio.open(
#     format=pyaudio.paInt16,
#     channels=1,
#     rate=48000,  # Force what Anker supports
#     input=True,
#     input_device_index=10,  # or find programmatically
#     frames_per_buffer=int(handler.frame_length * 44100 / 16000)
# )