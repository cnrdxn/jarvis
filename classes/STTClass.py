import asyncio
import numpy as np
from faster_whisper import WhisperModel
import webrtcvad
import sounddevice as sd
import time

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

class STT:
    def __init__(self, device_index, model_size="medium"):
        self.device_index = device_index
        self.sample_rate = 16000
        self.chunk_duration = 0.03 # this is in seconds, 0.3 required by webrtcvad
        self.chunk_size = int(self.sample_rate * self.chunk_duration)
        self.block_size = 1024

        self.buffer = []
        self.entire_buffer = []
        self.model = WhisperModel(model_size, compute_type="float16", device="cuda")
        self.vad = webrtcvad.Vad(2) # aggressiveness (higher = stricter)
        self.last_transcribe_time = time.time()
        self.last_actual_speech_time = time.time()
        self.time_without_actual_speech = 0.8
        self.actually_spoke = False
        self.transcribe_interval = 5  # seconds between partial transcriptions

        # New for overlap support
        self.last_audio_tail = None
        self.overlap_duration = 0.1  # seconds to overlap



    async def listen(self):
        loop = asyncio.get_event_loop()

        # check to see if anythings connected at all
        try:
            device_info = sd.query_devices(self.device_index)
            if device_info['max_input_channels'] < 1:
                print(f"[STT] Error: Device index {self.device_index} is not an input device.")
                return
        except Exception as e:
            print(f"[STT] Error querying device index {self.device_index}: {e}")
            return

        stream = sd.InputStream(
            samplerate=self.sample_rate,
            channels=1,
            dtype="int16",
            blocksize=self.block_size, # how much audio before calling callback
            device=self.device_index,
            callback=self._callback
        )

        print("STT listening...")
        with stream:
            while True:
                if time.time() - self.last_actual_speech_time > self.time_without_actual_speech and self.actually_spoke:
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
                    print(f"nah: {time.time() - self.last_actual_speech_time} and {len(self.buffer)}")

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
        segments, _ = self.model.transcribe(audio, language="en", condition_on_previous_text=False, beam_size=5)
        return " ".join([seg.text for seg in segments])