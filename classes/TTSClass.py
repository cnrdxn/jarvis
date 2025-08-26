import threading
import queue
import time
import uuid
import asyncio
from elevenlabs import ElevenLabs, stream

from classes.Config import Config

class TTS:
    def __init__(self, visual_sync_callback=None) -> None:
        # Visual sync callback for broadcasting TTS events
        self.visual_sync_callback = visual_sync_callback
        # elevenlabs stuff
        self.client = ElevenLabs(
            api_key=Config().get_key("API_KEYS", "eleven_labs_tts"),
        )
        self.voice = "ZsPLactLKd7ycBwaFfCJ" # jarvis
        self.voice_settings = {
            "speed": 0.90,
            "stability": 0.64,
            "similarity_boost": 0.58,
            "use_speaker_boost": True,
        }
        # self.model_id = "eleven_flash_v2_5" # speedy (cheaper)
        self.model_id = "eleven_multilingual_v2" # good for jarvis

        # async stuff (so i can constantly throw stuff at the API)
        self.queue = queue.Queue() # queue of stuff to speak (will be strings)
        self.worker_thread = threading.Thread(target=self._process_queue) # start up another thread that launches the 
                                                                          # function "_process_queue" that processes 
                                                                          # the queue
        self.worker_thread.daemon = True # if the whole program is killed, die too
        self.worker_thread.start()

        self.websocket = None
    
    def _call_visual_sync_callback(self, event_data):
        """Safely call the visual sync callback from worker thread"""
        if not self.visual_sync_callback:
            return
        
        try:
            # Try to get the running event loop
            import threading
            
            # Look for the main thread's event loop
            main_thread = None
            for thread in threading.enumerate():
                if thread.name == 'MainThread':
                    main_thread = thread
                    break
            
            if main_thread:
                # Try different ways to get the event loop
                event_loop = None
                
                # Method 1: Try to get from thread local storage
                if hasattr(main_thread, '_loop'):
                    event_loop = main_thread._loop
                
                # Method 2: Use a global loop reference if available
                if not event_loop:
                    try:
                        # This will work if there's a running loop in any thread
                        all_tasks = asyncio.all_tasks()
                        if all_tasks:
                            # Get loop from any existing task
                            event_loop = next(iter(all_tasks)).get_loop()
                    except:
                        pass
                
                # Method 3: Try to create a new task directly
                if not event_loop:
                    try:
                        # This is a hack - try to schedule on any available loop
                        future = asyncio.ensure_future(self.visual_sync_callback(event_data))
                        return
                    except:
                        pass
                
                if event_loop:
                    asyncio.run_coroutine_threadsafe(
                        self.visual_sync_callback(event_data), 
                        event_loop
                    )
                else:
                    # Last resort - try to run in a new loop (this might not work well)
                    try:
                        asyncio.run(self.visual_sync_callback(event_data))
                    except Exception:
                        pass  # Fail silently for performance
                
        except Exception:
            pass  # Fail silently for performance

    def play_specified_audio(self, text_to_speak: str):
        self.queue.put(text_to_speak)

    def _process_queue(self):
        while True:
            current_text = self.queue.get()
            if current_text is None:
                break # apparently allows clean shutdown
            
            # Generate unique response ID for tracking
            response_id = str(uuid.uuid4())
            
            # Broadcast TTS start event if callback is provided
            if self.visual_sync_callback:
                self._call_visual_sync_callback({
                    'type': 'tts_start',
                    'response_id': response_id,
                    'text': current_text,
                    'estimated_duration': len(current_text) * 0.1,  # Rough estimate
                    'timestamp': time.time()
                })
            
            # stream the audio
            audio_stream = self.client.text_to_speech.convert_as_stream(
                text = current_text,
                voice_id = self.voice,
                model_id = "eleven_flash_v2_5"
            )
            stream(audio_stream)
            
            # Broadcast TTS end event if callback is provided
            if self.visual_sync_callback:
                self._call_visual_sync_callback({
                    'type': 'tts_end',
                    'response_id': response_id,
                    'timestamp': time.time()
                })
            
            self.queue.task_done()

    def play_test_audio(self):
        audio_stream = self.client.text_to_speech.convert_as_stream(
            text = "Your flight to London is scheduled to depart at 11:00 PM, sir. I've sent the itinerary to your phone.",
            voice_id = "onwK4e9ZLuTAKqWW03F9",
            model_id = "eleven_flash_v2_5",
            voice_settings = {
                "stability": 0.66,
                "similarity_boost": 0.64,
                "use_speaker_boost": True,
                "speed": 1.10   # <--- 1.0 is normal speed, 1.2 is 20% faster, 0.8 is slower
            }
        )

        stream(audio_stream)

    def wait_until_done(self):
        self.queue.join()



    