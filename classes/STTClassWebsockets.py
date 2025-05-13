import asyncio
import numpy as np
from faster_whisper import WhisperModel
import webrtcvad
import sounddevice as sd
import time
import socket

def merge_texts(prev_text, new_text, max_overlap=5):
    prev_words = prev_text.strip().split()
    new_words = new_text.strip().split()

    # Check decreasing window sizes
    for overlap in range(min(len(prev_words), len(new_words), max_overlap), 0, -1):
        if prev_words[-overlap:] == new_words[:overlap]:
            return " ".join(prev_words + new_words[overlap:])
    
    return prev_text + " " + new_text

def prep_text_for_addition(text):
    return text.replace(".", "").replace("  ", " ")

class STTServer:
    def __init__(self, device_index, model_size="medium"):
        self.device_index = device_index
        self.sample_rate = 16000
        self.chunk_duration = 0.03 # this is in seconds, 0.3 required by webrtcvad
        self.chunk_size = int(self.sample_rate * self.chunk_duration)
        self.block_size = 1024

        self.buffer = []
        self.entire_buffer = []
        self.model = WhisperModel(model_size, compute_type="float16", device="cuda")
        self.vad = webrtcvad.Vad(3) # aggressiveness (higher = stricter)
        self.last_transcribe_time = time.time()
        self.last_actual_speech_time = time.time()
        self.time_without_actual_speech = 0.8
        self.actually_spoke = False
        self.transcribe_interval = 5  # seconds between partial transcriptions

        # conversation functionality
        self.end_conversation_time_seconds = 5

        # New for overlap support
        self.last_audio_tail = None
        self.overlap_duration = 0.1  # seconds to overlap

        # TCP shit
        # establishes a socket on the port
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        # binds the socket to an address and a port
        self.sock.bind(('0.0.0.0', 8765))
        # says "listen (for one connection)"
        self.sock.listen(1)

        # TODO:
        # 1. def im_listening(): start TCP server and wait
        # 2. Pi: after wake word, TCP connect to server
        # 3. Server prints "hey" on connect
        # 4. THEN add streaming
        # print("[STT] Waiting for audio connection...")
        # self.conn, addr = sock.accept()
        # print(f"[STT] Connected to {addr}")

    # this carries over to next interaction, which we don't want
    def initiate_values(self):
        self.buffer = []
        self.entire_buffer = []
        self.last_transcribe_time = time.time()
        self.last_actual_speech_time = time.time()
        self.actually_spoke = False
        self.end_conversation_time = time.time()

    # TODO:
    # 1. def im_listening(): start TCP server and wait
    # 2. Pi: after wake word, TCP connect to server
    # 3. Server prints "hey" on connect
    # 4. THEN add streaming

    # # start a TCP server
    # def _tcp_audio_listener(self):
    #     try:
    #         while True:
    #             data = conn.recv(self.block_size * 2)
    #             if not data:
    #                 break

    #             frames = len(data) // 2
    #             data_np = np.frombuffer(data, dtype=np.int16).reshape(-1, 1)
    #             self._callback(data_np, frames, None, None)
    #     finally:
    #         conn.close()
    #         sock.close()
    
    async def receive(self):
        loop = asyncio.get_event_loop()
        self.initiate_values()

        stream = sd.InputStream(
            samplerate=self.sample_rate,
            channels=1,
            dtype="int16",
            blocksize=self.block_size, # how much audio before calling callback
            device=self.device_index,
            callback=self._callback
        )

        print("[STT] STT listening...")
        with stream:
            while True:
                if time.time() - self.last_actual_speech_time > self.end_conversation_time_seconds and not self.actually_spoke:
                    print("[STT] No actual speech detected. Returning empty response.")
                    return ""
                elif time.time() - self.last_actual_speech_time > self.time_without_actual_speech and self.actually_spoke:
                    if self.buffer:
                        audio = np.concatenate(self.buffer) # build all the audio
                        self.buffer.clear()
                        text = await loop.run_in_executor(None, self._transcribe, audio)
                        if text.strip():
                            print(f"[STT PARTIAL] {text}")
                            if self.entire_buffer:
                                merged = merge_texts(self.entire_buffer[-1], text)
                                self.entire_buffer[-1] = merged
                            else:
                                self.entire_buffer.append(text)

                    print("[STT] Assuming sentence is done")
                    return prep_text_for_addition(''.join(self.entire_buffer))
                else:
                    print(f"[STT] waiting for speech for: {round(time.time() - self.last_actual_speech_time, 2)} seconds (buffer: {len(self.buffer)})")

                await asyncio.sleep(0.1)

                # If still talking and enough time has passed, transcribe the audio
                if self.buffer and (time.time() - self.last_transcribe_time > self.transcribe_interval):
                    audio = self._prepare_audio_for_transcription()
                    text = await loop.run_in_executor(None, self._transcribe, audio)
                    if text.strip():
                        if any(char not in {' ', '.'} for char in text):
                            print(f"[STT PARTIAL] {text}")

                            if self.entire_buffer:
                                merged = merge_texts(self.entire_buffer[-1], text)
                                self.entire_buffer[-1] = merged
                            else:
                                self.entire_buffer.append(text)
                        else:
                            print(f"[STT PARTIAL (but doesn't count)] {text}")
                    self.last_transcribe_time = time.time()

    def _callback(self, indata, frames, time_info, status):
        audio = indata[:, 0].tobytes()

        if status:
            print(f"[STT] Audio stream status warning: {status}")

        for i in range(0, len(audio), 960):  # 960 bytes = 480 samples
            frame = audio[i:i+960]
            if len(frame) < 960:
                break

            if self.vad.is_speech(frame, sample_rate=self.sample_rate):
                self.last_actual_speech_time = time.time()
                self.actually_spoke = True
                self.buffer.append(np.frombuffer(frame, dtype=np.int16).astype(np.float32) / 32768)
            else:
                # Optional: could buffer a little silence to smooth things out
                pass

    def _prepare_audio_for_transcription(self):
        current_audio = np.concatenate(self.buffer)
        self.buffer.clear()

        if self.last_audio_tail is not None:
            audio = np.concatenate([self.last_audio_tail, current_audio])
        else:
            audio = current_audio

        # Update last tail
        samples_to_keep = int(self.overlap_duration * self.sample_rate)
        if len(current_audio) > samples_to_keep:
            self.last_audio_tail = current_audio[-samples_to_keep:]
        else:
            self.last_audio_tail = current_audio

        return audio

    def _transcribe(self, audio):
        segments, _ = self.model.transcribe(audio, language="en", condition_on_previous_text=False, beam_size=4)
        return " ".join([seg.text for seg in segments])