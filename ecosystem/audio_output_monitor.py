#!/usr/bin/env python3
"""
AudioOutputMonitor - Real-time system audio output monitoring for visual synchronization
Monitors audio being played through the system speakers/output to sync visual effects
"""

import pyaudio
import numpy as np
import threading
import time
import collections
from typing import Dict, Optional


class AudioOutputMonitor:
    """Real-time system audio output monitoring for visual synchronization"""
    
    def __init__(self, sample_rate=44100, chunk_size=1024, buffer_duration=0.5):
        """
        Initialize audio output monitor
        
        Args:
            sample_rate: Audio sample rate (44100 is standard for most systems)
            chunk_size: Size of audio chunks to process
            buffer_duration: Duration in seconds to keep in circular buffer
        """
        self.sample_rate = sample_rate
        self.chunk_size = chunk_size
        self.buffer_duration = buffer_duration
        
        # PyAudio setup
        self.audio = pyaudio.PyAudio()
        self.stream = None
        self.device_index = None
        
        # Monitoring state
        self.running = False
        self.thread = None
        
        # Audio analysis circular buffer
        self.buffer_size = int(buffer_duration * sample_rate / chunk_size)
        self.audio_buffer = collections.deque(maxlen=self.buffer_size)
        self.lock = threading.Lock()
        
        # Latest analysis results
        self.latest_analysis = {
            'rms': 0.0,
            'peak': 0.0,
            'voice_energy': 0.0,
            'is_active': False,
            'timestamp': time.time()
        }
        
        # Find suitable output monitoring device
        self._find_output_device()
    
    def _find_output_device(self):
        """Find a suitable audio output device for monitoring"""
        print("[AUDIO_MONITOR] Available audio devices:")
        
        # List all available devices
        for i in range(self.audio.get_device_count()):
            info = self.audio.get_device_info_by_index(i)
            print(f"  {i}: {info['name']} - Input channels: {info['maxInputChannels']}, Output channels: {info['maxOutputChannels']}")
        
        # Look for a suitable monitoring device
        # We want a device that can act as input (for monitoring) but represents system output
        monitor_devices = []
        
        for i in range(self.audio.get_device_count()):
            info = self.audio.get_device_info_by_index(i)
            device_name = info.get("name", "").lower()
            
            # Look for monitor/loopback devices first (PulseAudio monitor devices)
            if ("monitor" in device_name or "loopback" in device_name) and info.get("maxInputChannels", 0) > 0:
                monitor_devices.append((i, info, "monitor"))
                print(f"[AUDIO_MONITOR] Found monitor device: {info['name']}")
            
            # Fallback: Look for pulse devices that can act as input
            elif "pulse" in device_name and info.get("maxInputChannels", 0) > 0:
                monitor_devices.append((i, info, "pulse"))
        
        if monitor_devices:
            # Prefer monitor devices, then pulse devices
            monitor_devices.sort(key=lambda x: 0 if x[2] == "monitor" else 1)
            self.device_index = monitor_devices[0][0]
            print(f"[AUDIO_MONITOR] Selected device: {monitor_devices[0][1]['name']} (index {self.device_index})")
        else:
            print("[AUDIO_MONITOR] No suitable monitor device found - will use default input")
            self.device_index = None
    
    def start_monitoring(self):
        """Start audio output monitoring"""
        if self.running:
            return True
        
        try:
            # Open audio stream for monitoring
            self.stream = self.audio.open(
                format=pyaudio.paFloat32,
                channels=1,  # Mono for simplicity
                rate=self.sample_rate,
                input=True,
                input_device_index=self.device_index,
                frames_per_buffer=self.chunk_size,
                stream_callback=self._audio_callback
            )
            
            self.running = True
            self.stream.start_stream()
            
            # Start analysis thread
            self.thread = threading.Thread(target=self._analysis_worker, daemon=True)
            self.thread.start()
            
            print(f"[AUDIO_MONITOR] Started monitoring audio output (device index: {self.device_index})")
            return True
            
        except Exception as e:
            print(f"[AUDIO_MONITOR] Failed to start monitoring: {e}")
            return False
    
    def stop_monitoring(self):
        """Stop audio output monitoring"""
        self.running = False
        
        if self.stream:
            self.stream.stop_stream()
            self.stream.close()
            self.stream = None
        
        if self.thread:
            self.thread.join(timeout=2)
        
        print("[AUDIO_MONITOR] Stopped monitoring")
    
    def _audio_callback(self, in_data, frame_count, time_info, status):
        """PyAudio callback for processing audio data"""
        if not self.running:
            return (None, pyaudio.paComplete)
        
        # Convert audio data to numpy array
        audio_data = np.frombuffer(in_data, dtype=np.float32)
        
        # Add to circular buffer
        with self.lock:
            self.audio_buffer.append(audio_data.copy())
        
        return (None, pyaudio.paContinue)
    
    def _analysis_worker(self):
        """Background worker thread for audio analysis"""
        while self.running:
            try:
                # Get latest audio data
                with self.lock:
                    if not self.audio_buffer:
                        time.sleep(0.01)
                        continue
                    
                    # Combine recent audio chunks for analysis
                    recent_chunks = list(self.audio_buffer)[-5:]  # Last ~100ms of audio
                    if not recent_chunks:
                        continue
                    
                    combined_audio = np.concatenate(recent_chunks)
                
                # Calculate audio metrics
                rms = np.sqrt(np.mean(combined_audio ** 2))
                peak = np.max(np.abs(combined_audio))
                
                # Voice energy estimation (focus on mid frequencies)
                # Apply simple high-pass filter to reduce low-frequency noise
                if len(combined_audio) > 100:
                    # Simple high-pass: subtract moving average
                    window_size = min(50, len(combined_audio) // 4)
                    moving_avg = np.convolve(combined_audio, np.ones(window_size)/window_size, mode='same')
                    high_passed = combined_audio - moving_avg
                    voice_energy = np.sqrt(np.mean(high_passed ** 2))
                else:
                    voice_energy = rms
                
                # Determine if audio is active
                is_active = rms > 0.001  # Threshold for active audio
                
                # Update latest analysis
                with self.lock:
                    self.latest_analysis = {
                        'rms': float(rms),
                        'peak': float(peak),
                        'voice_energy': float(voice_energy),
                        'is_active': is_active,
                        'timestamp': time.time()
                    }
                
                # Sleep briefly to avoid excessive CPU usage
                time.sleep(0.02)  # ~50Hz update rate
                
            except Exception as e:
                print(f"[AUDIO_MONITOR] Analysis error: {e}")
                time.sleep(0.1)
    
    def get_latest_analysis(self):
        """Get the latest audio analysis results"""
        with self.lock:
            return self.latest_analysis.copy()
    
    def cleanup(self):
        """Clean up resources"""
        self.stop_monitoring()
        if self.audio:
            self.audio.terminate()


# Test function for standalone testing
def test_audio_monitor():
    """Test function to verify AudioOutputMonitor works correctly"""
    print("=== AudioOutputMonitor Test ===")
    print("This will monitor system audio output for 10 seconds.")
    print("Play some music or speak to test amplitude detection.")
    
    monitor = AudioOutputMonitor()
    
    if not monitor.start_monitoring():
        print("Failed to start audio monitoring!")
        return False
    
    try:
        # Monitor for 10 seconds
        for i in range(100):  # 10 seconds at 10Hz display rate
            analysis = monitor.get_latest_analysis()
            rms_db = 20 * np.log10(max(analysis['rms'], 1e-10))  # Convert to dB
            
            # Create simple ASCII bar graph
            bar_length = max(0, min(50, int((rms_db + 60) / 60 * 50)))  # Map -60dB to 0dB to 0-50 chars
            bar = "█" * bar_length + "░" * (50 - bar_length)
            
            print(f"\r[{i//10 + 1}/10] RMS: {analysis['rms']:.4f} ({rms_db:+6.1f}dB) Voice: {analysis['voice_energy']:.4f} |{bar}| Active: {analysis['is_active']}", end="", flush=True)
            
            time.sleep(0.1)
        
        print()  # New line after progress display
        print("Test completed successfully!")
        return True
        
    except KeyboardInterrupt:
        print("\nTest interrupted by user")
        return False
    
    finally:
        monitor.stop_monitoring()
        monitor.cleanup()


if __name__ == "__main__":
    success = test_audio_monitor()
    exit(0 if success else 1)