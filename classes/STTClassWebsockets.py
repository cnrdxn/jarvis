import asyncio
import numpy as np
from faster_whisper import WhisperModel
import webrtcvad
import sounddevice as sd
import time
from fuzzywuzzy import fuzz
import string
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
    def __init__(self, model_size="medium"):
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
        self.end_conversation_time_seconds = 4

        self.last_thing_said = ""

        # new for overlap support
        self.last_audio_tail = None
        self.overlap_duration = 0.1  # seconds to overlap

        # TCP shit
        # establishes a socket on the port
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        # binds the socket to an address and a port
        self.sock.bind(('0.0.0.0', 8765))
        # says "listen (for one connection)"
        self.sock.listen(1)

    # this carries over to next interaction, which we don't want
    def initiate_values(self, reset=False):
        self.buffer = []
        self.entire_buffer = []
        self.last_transcribe_time = time.time()
        self.actually_spoke = False
        self.last_tts_time = time.time()

        if not reset:
            self.last_actual_speech_time = time.time()

    def listening(self):
        print("listening...")
        self.conn, self.addr = self.sock.accept()
        while True:
            data = self.conn.recv(1024)
            if data:
                print("bonk")


    # checks for echos
    def is_echo_or_hallucination(self, text, threshold=85):
        translator = str.maketrans('', '', string.punctuation)
        text_clean = text.lower().translate(translator).strip()
        last_clean = self.last_thing_said.lower().translate(translator).strip()

        # whisper hallucinates a shit ton, this checks for those
        hallucinated_phrases = {
            "thanks for watching",
            "thank you for watching",
            "subscribe for more",
            "don't forget to like and subscribe",
            "make sure to hit that like button",
            "leave a comment below",
            "smash that subscribe button",
            "turn on notifications",
            "click the bell icon",
            "check out the link in the description",
            "i'll see you in the next video",
            "thanks for tuning in",
            "see you in the next one",
            "that's all for today",
            "until next time",
            "goodbye everyone",
            "support the channel",
            "like, comment, and subscribe",
            "thanks again for watching",
            "see you soon",
            "take care",
            "bye for now",
            "appreciate you watching",
            "remember to subscribe",
        }

        # shortcut: if text is fully in last_thing_said, immediately return True
        if text_clean in last_clean:
            print(f"[STT] ECHO DETECTED (substring match): '{text}' in '{self.last_thing_said}'")
            return True

        # sliding window fuzzy check
        window_size = len(text_clean)
        for i in range(0, len(last_clean) - window_size + 1):
            window = last_clean[i:i + window_size]
            similarity = fuzz.ratio(text_clean, window)
            if similarity >= threshold:
                print(f"[STT] ECHO DETECTED (similarity {similarity}%): '{text}' vs. '{window}'")
                return True

        if text_clean in hallucinated_phrases:
            print(f"[STT] HALLUCINATION DETECTED: {text_clean}")
            return True

        print(f"[STT] NOT an echo or hallucination: '{text}' not found similar in '{self.last_thing_said}'")
        return False

    async def receive_and_transcribe(self):
        print("[STT] Sending RESUME to client")
        self.conn.sendall(b'r')  # resume listening
        loop = asyncio.get_event_loop()
        self.initiate_values()

        print("[STT] STT listening...")

        while True:
            try:
                # receive raw audio data asynchronously using a thread executor
                data = self.conn.recv(self.block_size * 2)
                if not data:
                    print("[STT] Connection closed by client.")
                    return ""

                # convert the raw bytes into NumPy array (same as InputStream would've)
                frames = len(data) // 2
                data_np = np.frombuffer(data, dtype=np.int16).reshape(-1, 1)

                # feed it to your existing callback (this stays unchanged)
                self._callback(data_np, frames, None, None)

            except BlockingIOError:
                pass  # no data available yet; ignore and continue

            await asyncio.sleep(0.01)  # yield to event loop

            # old logic, exactly the same
            if time.time() - self.last_tts_time < 0.1:  # 500ms lockout
                print("[STT] Cooling down to avoid echo")
                await asyncio.sleep(0.01)
                continue
            if time.time() - self.last_actual_speech_time > self.end_conversation_time_seconds and not self.actually_spoke:
                print("[STT] No actual speech detected. Returning empty response.")
                print("[STT] Sending PAUSE to client")
                self.conn.sendall(b'p')  # pause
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

                print(f"[STT] Assuming sentence is done")
                final_transmission = prep_text_for_addition(''.join(self.entire_buffer))
                print(f"[STT] Setting last thing said to: {final_transmission}")
                if self.is_echo_or_hallucination(final_transmission):
                    self.initiate_values(reset=True)
                    continue
                else:
                    self.last_thing_said = final_transmission
                    print("[STT] Sending PAUSE to client")
                    self.conn.sendall(b'p')  # pause
                    return final_transmission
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
        print("callback hit")
        audio = indata[:, 0].tobytes()

        if status:
            print(f"[STT] Audio stream status warning: {status}")

        for i in range(0, len(audio), 960):  # 960 bytes = 480 samples
            frame = audio[i:i+960]
            if len(frame) < 960:
                break

            if self.vad.is_speech(frame, sample_rate=self.sample_rate):
                print("speech")
                self.last_actual_speech_time = time.time()
                self.actually_spoke = True
                self.buffer.append(np.frombuffer(frame, dtype=np.int16).astype(np.float32) / 32768)
            else:
                # Optional: could buffer a little silence to smooth things out
                print("not speech")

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

    def wait_for_tcp_connection(self):
        print("[STT] Waiting for TCP client connection...")
        self.conn, self.addr = self.sock.accept()
        self.conn.setblocking(False)
        print(f"[STT] Connected to {self.addr[0]}:{self.addr[1]}")

    def close_and_reset_tcp_connection(self):
        if hasattr(self, 'conn') and self.conn:
            try:
                self.conn.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass  # Connection might already be closed
            self.conn.close()
            self.conn = None

        if hasattr(self, 'addr'):
            self.addr = None

        print("[STT] TCP connection closed and reset.")