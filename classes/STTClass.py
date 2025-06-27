import asyncio
import numpy as np
from faster_whisper import WhisperModel
import webrtcvad
import sounddevice as sd
import time
from fuzzywuzzy import fuzz
import string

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
    def __init__(self, device_index, model_size="base.en"):
        self.device_index = device_index
        self.sample_rate = 16000
        self.chunk_duration = 0.03 # this is in seconds, 0.3 required by webrtcvad
        self.chunk_size = int(self.sample_rate * self.chunk_duration)
        self.block_size = 1024

        self.buffer = []
        self.entire_buffer = []
        self.prebuffer = []
        self.model = WhisperModel(model_size, compute_type="float16", device="cuda")
        self.vad = webrtcvad.Vad(2) # aggressiveness (higher = stricter)
        self.last_transcribe_time = time.time()
        self.last_actual_speech_time = time.time()
        self.time_without_actual_speech = 0.8
        self.actually_spoke = False
        self.transcribe_interval = 5  # seconds between partial transcriptions

        # conversation functionality
        self.end_conversation_time_seconds = 2

        self.last_thing_said = ""

        # new for overlap support
        self.last_audio_tail = None
        self.overlap_duration = 0.1  # seconds to overlap

    # this carries over to next interaction, which we don't want
    def initiate_values(self, reset=False):
        self.buffer = []
        self.entire_buffer = []
        self.last_transcribe_time = time.time()
        self.actually_spoke = False
        self.last_tts_time = time.time()

        if not reset:
            self.last_actual_speech_time = time.time()

    # checks for echos
    def is_echo_or_hallucination(self, text, threshold=85):
        translator = str.maketrans('', '', string.punctuation)
        text_clean = text.lower().translate(translator).strip()
        last_clean = self.last_thing_said.lower().translate(translator).strip()

        # whisper hallucinates a shit ton, this checks for those
        hallucinated_phrases = {
            "thanks for watching",
            "thank you for watching",
            "ill see you next time",
            "i'll see you next time",
            "thank you very much",
            "thank you",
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
            "like comment and subscribe",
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

    def _contains_termination_keywords(self, text):
        """Check if text contains nevermind/forget it or override keywords"""
        text_lower = text.lower().strip()
        
        # Check for "nevermind forget it" (allowing for variations in spacing/punctuation)
        nevermind_patterns = [
            "nevermind forget it",
            "never mind forget it", 
            "nevermind, forget it",
            "never mind, forget it"
        ]
        
        # Check for "override"
        override_patterns = [
            "override"
        ]
        
        # Check nevermind patterns
        for pattern in nevermind_patterns:
            if pattern in text_lower:
                return True
                
        # Check override patterns
        for pattern in override_patterns:
            if pattern in text_lower:
                return True
                
        return False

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

                    print(f"[STT] Assuming sentence is done")
                    final_transmission = prep_text_for_addition(''.join(self.entire_buffer))
                    print(f"[STT] Setting last thing said to: {final_transmission}")
                    if self.is_echo_or_hallucination(final_transmission):
                        self.initiate_values(reset=True)
                        continue
                    else:
                        # Check for termination keywords
                        if self._contains_termination_keywords(final_transmission):
                            print(f"[STT] Termination keywords detected, signaling termination")
                            return "TERMINATE_WITH_ACKNOWLEDGMENT"
                        
                        self.last_thing_said = final_transmission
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

    # def _callback(self, indata, frames, time_info, status):
    #     audio = indata[:, 0].tobytes()

    #     if status:
    #         print(f"[STT] Audio stream status warning: {status}")

    #     for i in range(0, len(audio), 960):  # 960 bytes = 480 samples
    #         frame = audio[i:i+960]
    #         if len(frame) < 960:
    #             break

    #         if self.vad.is_speech(frame, sample_rate=self.sample_rate):
    #             self.last_actual_speech_time = time.time()
    #             self.actually_spoke = True
    #             self.buffer.append(np.frombuffer(frame, dtype=np.int16).astype(np.float32) / 32768)
    #         else:
    #             # Optional: could buffer a little silence to smooth things out
    #             pass

    def _callback(self, indata, frames, time_info, status):
        audio = indata[:, 0].tobytes()

        if status:
            print(f"[STT] Audio stream status warning: {status}")

        for i in range(0, len(audio), 960):  # 960 bytes = 480 samples (30ms)
            frame = audio[i:i+960]
            if len(frame) < 960:
                break

            # maintain rolling prebuffer (~300ms of audio = 10 frames) (so he can hear previous audio)
            self.prebuffer.append(frame)
            if len(self.prebuffer) > 10:
                self.prebuffer.pop(0)

            if self.vad.is_speech(frame, sample_rate=self.sample_rate):
                self.last_actual_speech_time = time.time()
                self.actually_spoke = True

                # If this is the first frame of speech in a new segment, prepend the prebuffer
                if not self.buffer:
                    self.buffer.extend([
                        np.frombuffer(f, dtype=np.int16).astype(np.float32) / 32768
                        for f in self.prebuffer
                    ])
                self.buffer.append(np.frombuffer(frame, dtype=np.int16).astype(np.float32) / 32768)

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