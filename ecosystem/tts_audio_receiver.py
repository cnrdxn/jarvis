#!/usr/bin/env python3
"""
TTSAudioReceiver - Receives TTS audio events from brain server for visual synchronization
Replaces AudioMonitor in visual client to react to Jarvis speaking instead of user input
"""

import asyncio
import websockets
import json
import time
import threading
from typing import Dict, Optional


class TTSAudioReceiver:
    """Receives TTS audio events from brain server for visual synchronization"""
    
    def __init__(self, brain_host="localhost", brain_port=8001):
        self.brain_host = brain_host
        self.brain_port = brain_port
        self.websocket = None
        self.running = False
        self.thread = None
        
        # Latest audio analysis results (mimics AudioMonitor interface)
        self.latest_analysis = {
            'rms': 0.0,
            'voice_energy': 0.0,
            'is_speech': False,
            'timestamp': time.time()
        }
        
        # Event loop for WebSocket handling
        self.loop = None
        
    def get_latest_analysis(self):
        """Get the latest audio analysis results (compatible with AudioMonitor interface)"""
        return self.latest_analysis.copy()
    
    def start_monitoring(self):
        """Start TTS audio monitoring (compatible with AudioMonitor interface)"""
        if self.running:
            return True
        
        self.running = True
        self.thread = threading.Thread(target=self._run_websocket_client, daemon=True)
        self.thread.start()
        
        # Wait a moment for connection to establish
        time.sleep(0.5)
        
        print(f"[TTS_RECEIVER]: Started monitoring TTS audio from {self.brain_host}:{self.brain_port}")
        return True
    
    def stop_monitoring(self):
        """Stop TTS audio monitoring (compatible with AudioMonitor interface)"""
        self.running = False
        if self.loop:
            try:
                asyncio.run_coroutine_threadsafe(self._close_websocket(), self.loop)
            except:
                pass
        
        if self.thread:
            self.thread.join(timeout=2)
        
        print("[TTS_RECEIVER]: Stopped monitoring")
    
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
    
    async def _handle_tts_event(self, message):
        """Handle TTS audio events from brain server"""
        try:
            event = json.loads(message)
            event_type = event.get('type', '')
            
            if event_type == 'tts_start':
                print(f"[TTS_RECEIVER]: TTS started - {event.get('response_id', 'unknown')}")
                # Set speech state to true when TTS starts
                self.latest_analysis = {
                    'rms': 0.5,  # Moderate level to trigger visual response
                    'voice_energy': 0.6,
                    'is_speech': True,
                    'timestamp': time.time()
                }
                
            elif event_type == 'tts_audio_data':
                # Update with real audio data from TTS
                self.latest_analysis = {
                    'rms': event.get('rms', 0.0),
                    'voice_energy': event.get('voice_energy', 0.0),
                    'is_speech': True,
                    'timestamp': event.get('timestamp', time.time())
                }
                
            elif event_type == 'tts_end':
                print(f"[TTS_RECEIVER]: TTS ended - {event.get('response_id', 'unknown')}")
                # Set speech state to false when TTS ends
                self.latest_analysis = {
                    'rms': 0.0,
                    'voice_energy': 0.0,
                    'is_speech': False,
                    'timestamp': time.time()
                }
                
            else:
                print(f"[TTS_RECEIVER]: Unknown event type: {event_type}")
                
        except json.JSONDecodeError:
            print(f"[TTS_RECEIVER]: Invalid JSON message: {message}")
        except Exception as e:
            print(f"[TTS_RECEIVER]: Error handling TTS event: {e}")


# Test function for standalone testing
async def test_tts_receiver():
    """Test function to verify TTSAudioReceiver works correctly"""
    print("=== TTSAudioReceiver Test ===")
    
    receiver = TTSAudioReceiver()
    
    print("Starting TTS receiver...")
    receiver.start_monitoring()
    
    # Monitor for 10 seconds
    for i in range(10):
        analysis = receiver.get_latest_analysis()
        print(f"[{i+1}/10] RMS: {analysis['rms']:.3f}, Voice: {analysis['voice_energy']:.3f}, Speech: {analysis['is_speech']}")
        await asyncio.sleep(1)
    
    print("Stopping TTS receiver...")
    receiver.stop_monitoring()
    print("Test completed!")


if __name__ == "__main__":
    asyncio.run(test_tts_receiver())