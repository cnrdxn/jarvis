import asyncio
import sounddevice as sd
from pydub import AudioSegment
import numpy as np
import io
from websockets.asyncio.server import serve

SAMPLE_RATE = 24000
CHANNELS = 1
MIN_BUFFER_SIZE = 5000

async def handler(websocket):
    stream = sd.OutputStream(samplerate=SAMPLE_RATE, channels=CHANNELS, dtype='float32')
    stream.start()

    buffer = b''
    # same thing as a "while True: .recv()" but more graceful
    async for audio in websocket:
        if audio == "END":
            print("received end, but staying alive")
            continue

        buffer += audio

        if len(buffer) > MIN_BUFFER_SIZE:
            audio_segment = AudioSegment.from_file(io.BytesIO(buffer), format='mp3')
            samples = np.array(audio_segment.get_array_of_samples()).astype(np.float32) / 32768.0

            stream.write(samples)

            buffer = b''

async def server_func():
    async with serve(handler, "", 8001, ping_interval=5, ping_timeout=30) as server:
        await server.serve_forever()

if __name__ == "__main__":
    print("theoretically im running...")
    asyncio.run(server_func())