#!/usr/bin/env python3
"""
TTSAudioReceiver - Receives TTS audio events from brain server for visual synchronization
Replaces AudioMonitor in visual client to react to Jarvis speaking instead of user input
Now includes real-time audio output monitoring for amplitude-based visual sync
"""

import asyncio
import websockets
import json
import time
import threading
from typing import Dict, Optional

try:
    from ecosystem.audio_output_monitor import AudioOutputMonitor
    AUDIO_MONITOR_AVAILABLE = True
except ImportError:
    print("[TTS_RECEIVER]: AudioOutputMonitor not available, using fixed amplitude values")
    AUDIO_MONITOR_AVAILABLE = False


class TTSAudioReceiver:
    """Receives TTS audio events from brain server for visual synchronization with real-time amplitude tracking"""
    
    def __init__(self, brain_host="localhost", brain_port=8001, enable_amplitude_monitoring=True):
        self.brain_host = brain_host
        self.brain_port = brain_port
        self.websocket = None
        self.running = False
        self.thread = None
        
        # Audio output monitoring for real-time amplitude
        self.enable_amplitude_monitoring = enable_amplitude_monitoring and AUDIO_MONITOR_AVAILABLE
        self.audio_monitor = None
        self.is_speech_active = False
        self.amplitude_thread = None
        
        # Latest audio analysis results (mimics AudioMonitor interface)
        self.latest_analysis = {
            'rms': 0.0,
            'voice_energy': 0.0,
            'is_speech': False,
            'timestamp': time.time()
        }
        
        # Event loop for WebSocket handling
        self.loop = None
        
        # Initialize audio monitor if available
        if self.enable_amplitude_monitoring:
            try:
                self.audio_monitor = AudioOutputMonitor()
                print("[TTS_RECEIVER]: AudioOutputMonitor initialized for real-time amplitude tracking")
            except Exception as e:
                print(f"[TTS_RECEIVER]: Failed to initialize AudioOutputMonitor: {e}")
                self.enable_amplitude_monitoring = False
        
    def get_latest_analysis(self):
        """Get the latest audio analysis results (compatible with AudioMonitor interface)"""
        return self.latest_analysis.copy()
    
    def start_monitoring(self):
        """Start TTS audio monitoring (compatible with AudioMonitor interface)"""
        if self.running:
            return True
        
        self.running = True
        
        # Start audio output monitoring if available
        if self.enable_amplitude_monitoring and self.audio_monitor:
            if not self.audio_monitor.start_monitoring():
                print("[TTS_RECEIVER]: Failed to start audio output monitoring, using fixed values")
                self.enable_amplitude_monitoring = False
            else:
                # Start amplitude monitoring thread
                self.amplitude_thread = threading.Thread(target=self._amplitude_monitoring_worker, daemon=True)
                self.amplitude_thread.start()
        
        # Start websocket client thread
        self.thread = threading.Thread(target=self._run_websocket_client, daemon=True)
        self.thread.start()
        
        # Wait a moment for connection to establish
        time.sleep(0.5)
        
        print(f"[TTS_RECEIVER]: Started monitoring TTS audio from {self.brain_host}:{self.brain_port}")
        if self.enable_amplitude_monitoring:
            print("[TTS_RECEIVER]: Real-time amplitude monitoring enabled")
        return True
    
    def stop_monitoring(self):
        """Stop TTS audio monitoring (compatible with AudioMonitor interface)"""
        self.running = False
        self.is_speech_active = False
        
        # Stop websocket connection
        if self.loop:
            try:
                asyncio.run_coroutine_threadsafe(self._close_websocket(), self.loop)
            except:
                pass
        
        # Stop audio output monitoring
        if self.enable_amplitude_monitoring and self.audio_monitor:
            self.audio_monitor.stop_monitoring()
        
        # Wait for threads to finish
        if self.thread:
            self.thread.join(timeout=2)
        if self.amplitude_thread:
            self.amplitude_thread.join(timeout=2)
        
        print("[TTS_RECEIVER]: Stopped monitoring")
    
    def _amplitude_monitoring_worker(self):
        """Background worker thread that continuously updates amplitude during speech"""
        print("[TTS_RECEIVER]: Started amplitude monitoring worker")
        
        while self.running:
            try:
                if self.is_speech_active and self.audio_monitor:
                    # Get real-time audio analysis from the output monitor
                    audio_analysis = self.audio_monitor.get_latest_analysis()
                    
                    # Scale the values appropriately for visual effects
                    # Audio monitor gives raw values, we need to scale them for visual sync
                    scaled_rms = min(1.0, max(0.0, audio_analysis['rms'] * 50))  # Scale up from very small values
                    scaled_voice_energy = min(1.0, max(0.0, audio_analysis['voice_energy'] * 50))
                    
                    # Update analysis with real-time data
                    self.latest_analysis = {
                        'rms': scaled_rms,
                        'voice_energy': scaled_voice_energy,
                        'is_speech': self.is_speech_active and audio_analysis['is_active'],
                        'timestamp': audio_analysis['timestamp']
                    }
                    
                    # Debug: Show amplitude updates (only occasionally to avoid spam)
                    current_time = time.time()
                    if not hasattr(self, '_last_debug_time'):
                        self._last_debug_time = 0
                    if current_time - self._last_debug_time > 2:  # Every 2 seconds
                        print(f"[TTS_RECEIVER]: Amplitude update - raw_rms={audio_analysis['rms']:.4f}, scaled_rms={scaled_rms:.3f}, is_speech={self.latest_analysis['is_speech']}")
                        self._last_debug_time = current_time
                    
                    # Gradual fade-out for smoother transitions when audio becomes quiet
                    if audio_analysis['rms'] < 0.0005:  # Very quiet threshold
                        current_rms = self.latest_analysis.get('rms', 0.0)
                        if current_rms > 0.05:  # Only fade if we're above minimum visual threshold
                            self.latest_analysis['rms'] = max(0.05, current_rms * 0.95)  # Gradual fade
                
                # Sleep briefly to avoid excessive CPU usage but maintain responsiveness
                time.sleep(0.02)  # 50Hz update rate
                
            except Exception as e:
                print(f"[TTS_RECEIVER]: Amplitude monitoring error: {e}")
                time.sleep(0.1)  # Longer sleep on error
        
        print("[TTS_RECEIVER]: Amplitude monitoring worker stopped")
    
    def _run_websocket_client(self):
        """Run WebSocket client in separate thread"""
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        
        try:
            self.loop.run_until_complete(self._websocket_client())
        except Exception as e:
            print(f"[TTS_RECEIVER]: WebSocket client error: {e}")
        finally:
            self.loop.close()
    
    async def _close_websocket(self):
        """Close WebSocket connection"""
        if self.websocket:
            await self.websocket.close()
    
    async def _websocket_client(self):
        """WebSocket client that connects to brain server"""
        uri = f"ws://{self.brain_host}:{self.brain_port}/"
        
        while self.running:
            try:
                print(f"[TTS_RECEIVER]: Connecting to {uri}...")
                async with websockets.connect(uri) as websocket:
                    self.websocket = websocket
                    print("[TTS_RECEIVER]: Connected to brain server")
                    
                    # Identify as visual sync client
                    await websocket.send("VISUAL_SYNC_CLIENT")
                    print("[TTS_RECEIVER]: Sent visual sync client identification")
                    
                    # Listen for TTS events
                    async for message in websocket:
                        await self._handle_tts_event(message)
                        
            except websockets.exceptions.ConnectionClosed:
                if self.running:
                    print("[TTS_RECEIVER]: Connection closed, attempting to reconnect...")
                    await asyncio.sleep(2)
            except Exception as e:
                if self.running:
                    print(f"[TTS_RECEIVER]: Connection error: {e}, retrying in 2 seconds...")
                    await asyncio.sleep(2)
        
        print("[TTS_RECEIVER]: WebSocket client stopped")
    
    def _handle_tts_event_sync(self, message):
        """Handle TTS audio events from brain server (synchronous version for testing)"""
        try:
            event = json.loads(message)
            event_type = event.get('type', '')
            
            if event_type == 'tts_start':
                print(f"[TTS_RECEIVER]: TTS started - {event.get('response_id', 'unknown')}")
                
                # Enable speech tracking for amplitude monitoring
                self.is_speech_active = True
                print(f"[TTS_RECEIVER]: Set is_speech_active = True, enable_amplitude_monitoring = {self.enable_amplitude_monitoring}")
                
                if not self.enable_amplitude_monitoring:
                    # Fallback to fixed values if amplitude monitoring is not available
                    self.latest_analysis = {
                        'rms': 0.5,  # Moderate level to trigger visual response
                        'voice_energy': 0.6,
                        'is_speech': True,
                        'timestamp': time.time()
                    }
                    print(f"[TTS_RECEIVER]: Using fallback values - RMS=0.5, Speech=True")
                else:
                    print(f"[TTS_RECEIVER]: Amplitude monitoring enabled, worker thread should update values")
                
            elif event_type == 'tts_audio_data':
                # This event type is for future use if brain server sends real audio data
                if not self.enable_amplitude_monitoring:
                    # Update with data from TTS if amplitude monitoring is not available
                    self.latest_analysis = {
                        'rms': event.get('rms', 0.5),
                        'voice_energy': event.get('voice_energy', 0.6),
                        'is_speech': True,
                        'timestamp': event.get('timestamp', time.time())
                    }
                
            elif event_type == 'tts_end':
                print(f"[TTS_RECEIVER]: TTS ended - {event.get('response_id', 'unknown')}")
                
                # Disable speech tracking
                self.is_speech_active = False
                print(f"[TTS_RECEIVER]: Set is_speech_active = False")
                
                # Set speech state to false when TTS ends
                self.latest_analysis = {
                    'rms': 0.0,
                    'voice_energy': 0.0,
                    'is_speech': False,
                    'timestamp': time.time()
                }
                print(f"[TTS_RECEIVER]: Reset analysis to idle state")
                
            else:
                print(f"[TTS_RECEIVER]: Unknown event type: {event_type}")
                
        except json.JSONDecodeError:
            print(f"[TTS_RECEIVER]: Invalid JSON message: {message}")
        except Exception as e:
            print(f"[TTS_RECEIVER]: Error handling TTS event: {e}")
    
    async def _handle_tts_event(self, message):
        """Handle TTS audio events from brain server (async wrapper)"""
        self._handle_tts_event_sync(message)


# Test function for standalone testing
async def test_tts_receiver():
    """Test function to verify TTSAudioReceiver works correctly"""
    print("=== TTSAudioReceiver Test (with Real-time Amplitude) ===")
    print("This test will monitor for TTS events from the brain server")
    print("and show real-time amplitude when TTS is active.")
    print("If no brain server is running, only connection attempts will be shown.")
    
    receiver = TTSAudioReceiver()
    
    print("Starting TTS receiver...")
    receiver.start_monitoring()
    
    # Monitor for 10 seconds
    for i in range(100):  # 10 seconds at 10Hz
        analysis = receiver.get_latest_analysis()
        
        # Create a simple amplitude bar
        amplitude_bar = "█" * max(0, int(analysis['rms'] * 20)) + "░" * max(0, 20 - int(analysis['rms'] * 20))
        
        print(f"\r[{(i//10) + 1}/10] RMS: {analysis['rms']:.3f} |{amplitude_bar}| Voice: {analysis['voice_energy']:.3f}, Speech: {analysis['is_speech']}", end="", flush=True)
        await asyncio.sleep(0.1)
    
    print()  # New line
    print("Stopping TTS receiver...")
    receiver.stop_monitoring()
    print("Test completed!")


if __name__ == "__main__":
    asyncio.run(test_tts_receiver())