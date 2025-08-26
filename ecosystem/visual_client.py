#!/usr/bin/env python3
"""
Jarvis Visual Interface - A standalone pygame-based visual interface that monitors
system audio output to display a pulsing circular ring with gradient colors and
particle effects synchronized with Jarvis's speech patterns.
"""

import pygame
import numpy as np
import pyaudio
import math
import time
import threading
import collections
import random
import sys
import argparse
from typing import Dict, List, Tuple, Optional


class VisualConfig:
    """Configuration class for visual customization"""
    
    # Color schemes for gradient ring
    JARVIS_GRADIENT = {
        'start': (0, 255, 255),    # Cyan
        'end': (255, 0, 255)       # Magenta
    }
    IRON_MAN_GRADIENT = {
        'start': (100, 150, 255),  # Blue
        'end': (255, 100, 100)     # Red
    }
    MATRIX_GRADIENT = {
        'start': (0, 255, 100),    # Green
        'end': (100, 255, 0)       # Lime
    }
    
    # Ring geometry
    DEFAULT_OUTER_RADIUS = 120
    DEFAULT_INNER_RADIUS = 80
    RING_THICKNESS = 40
    
    # Animation parameters
    PULSE_SENSITIVITY = 1.0      # Multiplier for audio response
    BREATHING_RATE = 0.3         # Hz for idle breathing
    ANIMATION_SMOOTHING = 0.1    # Interpolation speed
    GRADIENT_ROTATION_SPEED = 0.5 # Speed of gradient rotation
    
    # Visual effects
    ENABLE_GLOW = True
    ENABLE_PARTICLES = True
    ENABLE_GRADIENT_ROTATION = True
    BLOOM_INTENSITY = 0.7
    PARTICLE_DENSITY = 1.0       # Multiplier for particle emission
    
    # Audio processing
    SPEECH_THRESHOLD = 0.01      # RMS threshold for speech detection
    VOICE_FREQUENCY_RANGE = (85, 255)  # Hz range for voice detection


class AudioMonitor:
    """Real-time audio capture and analysis system"""
    
    def __init__(self, sample_rate=44100, chunk_size=1024):
        self.sample_rate = sample_rate
        self.chunk_size = chunk_size
        self.audio_buffer = collections.deque(maxlen=10)
        self.rms_threshold = VisualConfig.SPEECH_THRESHOLD
        self.voice_freq_range = VisualConfig.VOICE_FREQUENCY_RANGE
        
        self.audio = None
        self.stream = None
        self.running = False
        self.thread = None
        
        # Latest audio analysis results
        self.latest_analysis = {
            'rms': 0.0,
            'voice_energy': 0.0,
            'is_speech': False,
            'timestamp': time.time()
        }
    
    def find_default_output_device(self):
        """Find the default audio output device for monitoring"""
        try:
            self.audio = pyaudio.PyAudio()
            default_device = None
            
            # Look for default output device
            for i in range(self.audio.get_device_count()):
                device_info = self.audio.get_device_info_by_index(i)
                if device_info['maxOutputChannels'] > 0:
                    if default_device is None:
                        default_device = device_info
                    # Prefer devices with "default" in the name
                    if 'default' in device_info['name'].lower():
                        default_device = device_info
                        break
            
            return default_device
        except Exception as e:
            print(f"Error finding audio device: {e}")
            return None
    
    def analyze_audio_chunk(self, audio_data):
        """Analyze audio chunk for speech detection and energy levels"""
        try:
            # Convert to numpy array for processing
            samples = np.frombuffer(audio_data, dtype=np.float32)
            
            # RMS calculation for volume level
            rms = np.sqrt(np.mean(samples**2))
            
            # FFT for frequency analysis
            if len(samples) > 0:
                fft = np.fft.fft(samples)
                frequencies = np.fft.fftfreq(len(samples), 1/self.sample_rate)
                
                # Voice frequency range analysis (85-255 Hz fundamental)
                voice_mask = (frequencies >= self.voice_freq_range[0]) & (frequencies <= self.voice_freq_range[1])
                voice_band = np.abs(fft[voice_mask])
                voice_energy = np.sum(voice_band) if len(voice_band) > 0 else 0.0
            else:
                voice_energy = 0.0
            
            # Speech detection
            is_speech = rms > self.rms_threshold and voice_energy > 0.1
            
            return {
                'rms': rms,
                'voice_energy': voice_energy,
                'is_speech': is_speech,
                'timestamp': time.time()
            }
        except Exception as e:
            print(f"Error analyzing audio: {e}")
            return {
                'rms': 0.0,
                'voice_energy': 0.0,
                'is_speech': False,
                'timestamp': time.time()
            }
    
    def audio_callback(self, in_data, frame_count, time_info, status):
        """PyAudio callback for real-time audio processing"""
        if in_data:
            analysis = self.analyze_audio_chunk(in_data)
            self.latest_analysis = analysis
            self.audio_buffer.append(analysis)
        
        return (None, pyaudio.paContinue)
    
    def start_monitoring(self):
        """Start audio monitoring in a separate thread"""
        if self.running:
            return
        
        device = self.find_default_output_device()
        if not device:
            print("No suitable audio device found")
            return False
        
        try:
            # Create input stream to monitor system audio
            # Note: This might need adjustment based on system setup
            self.stream = self.audio.open(
                format=pyaudio.paFloat32,
                channels=1,
                rate=self.sample_rate,
                input=True,
                frames_per_buffer=self.chunk_size,
                stream_callback=self.audio_callback,
                input_device_index=device['index'] if 'index' in device else None
            )
            
            self.running = True
            self.stream.start_stream()
            print(f"Audio monitoring started on device: {device['name']}")
            return True
            
        except Exception as e:
            print(f"Error starting audio monitoring: {e}")
            return False
    
    def stop_monitoring(self):
        """Stop audio monitoring"""
        self.running = False
        if self.stream:
            self.stream.stop_stream()
            self.stream.close()
        if self.audio:
            self.audio.terminate()
    
    def get_latest_analysis(self):
        """Get the latest audio analysis results"""
        return self.latest_analysis.copy()


class ParticleSystem:
    """Dynamic particle system for enhanced visual effects"""
    
    def __init__(self):
        self.particles = []
        self.max_particles = 25  # Reduced from 50 for performance
        self.ring_particles = []  # Particles that follow the ring
        
    def emit_particles(self, center, outer_radius, inner_radius, audio_intensity, gradient_rotation):
        """Emit particles around the ring based on audio intensity"""
        # Reduced particle emission for better performance
        particle_count = int(audio_intensity * 8) + 2  # Reduced from 15+5
        
        for _ in range(particle_count):
            # Position particles around the ring
            angle = random.uniform(0, 2 * math.pi)
            radius = random.uniform(inner_radius - 20, outer_radius + 30)
            
            particle_x = center[0] + radius * math.cos(angle)
            particle_y = center[1] + radius * math.sin(angle)
            
            # Calculate particle color based on position and gradient
            gradient_position = (math.degrees(angle) + gradient_rotation) % 360 / 360.0
            
            # Use the ring's color scheme for particles
            color_start = (0, 255, 255)    # Cyan
            color_end = (255, 0, 255)      # Magenta
            
            # Interpolate between cyan and magenta
            r = int(color_start[0] + (color_end[0] - color_start[0]) * gradient_position)
            g = int(color_start[1] + (color_end[1] - color_start[1]) * gradient_position)
            b = int(color_start[2] + (color_end[2] - color_start[2]) * gradient_position)
            
            particle = {
                'pos': [particle_x, particle_y],
                'velocity': [random.uniform(-1, 1), random.uniform(-1, 1)],
                'life': random.uniform(0.8, 1.5),
                'max_life': random.uniform(0.8, 1.5),
                'size': random.uniform(2, 8),
                'color': (r, g, b),
                'brightness': random.uniform(0.7, 1.0),
                'pulse_phase': random.uniform(0, 2 * math.pi)
            }
            
            self.particles.append(particle)
            
        # Limit total particles
        if len(self.particles) > self.max_particles:
            self.particles = self.particles[-self.max_particles:]
    
    def update(self, delta_time):
        """Update all particles"""
        # Update all particles
        for particle in self.particles[:]:
            # Update position
            particle['pos'][0] += particle['velocity'][0] * delta_time * 60
            particle['pos'][1] += particle['velocity'][1] * delta_time * 60
            
            # Update life
            particle['life'] -= delta_time
            
            # Add slight gravitational pull toward center
            center_x, center_y = 400, 300  # Assume screen center
            dx = center_x - particle['pos'][0]
            dy = center_y - particle['pos'][1]
            distance = math.sqrt(dx*dx + dy*dy)
            
            if distance > 0:
                pull_strength = 0.1
                particle['velocity'][0] += (dx / distance) * pull_strength * delta_time
                particle['velocity'][1] += (dy / distance) * pull_strength * delta_time
            
            # Remove dead particles
            if particle['life'] <= 0:
                self.particles.remove(particle)
    
    def render(self, screen):
        """Render all particles"""
        for particle in self.particles:
            # Calculate alpha based on life remaining
            alpha = max(0, min(255, int(255 * (particle['life'] / particle['max_life']) * particle['brightness'])))
            
            # Skip particles with no alpha
            if alpha <= 0:
                continue
                
            # Add pulsing effect
            pulse_factor = 0.5 + 0.5 * math.sin(particle['pulse_phase'] + time.time() * 4)
            current_size = max(1, particle['size'] * pulse_factor)
            
            # Ensure valid color values
            r, g, b = particle['color']
            r = max(0, min(255, int(r)))
            g = max(0, min(255, int(g)))
            b = max(0, min(255, int(b)))
            
            # Simple circle rendering without complex surfaces
            center = (int(particle['pos'][0]), int(particle['pos'][1]))
            radius = max(1, int(current_size))
            
            # Draw particle as a simple circle
            pygame.draw.circle(screen, (r, g, b), center, radius)


class RingRenderer:
    """Visual rendering engine for the circular ring with gradient colors"""
    
    def __init__(self, screen):
        self.screen = screen
        self.center = (screen.get_width() // 2, screen.get_height() // 2)
        
        # Ring geometry
        self.outer_radius = VisualConfig.DEFAULT_OUTER_RADIUS
        self.inner_radius = VisualConfig.DEFAULT_INNER_RADIUS
        self.ring_thickness = VisualConfig.RING_THICKNESS
        
        # State variables
        self.current_state = "idle"
        self.target_outer_radius = VisualConfig.DEFAULT_OUTER_RADIUS
        self.current_outer_radius = float(VisualConfig.DEFAULT_OUTER_RADIUS)
        self.target_inner_radius = VisualConfig.DEFAULT_INNER_RADIUS
        self.current_inner_radius = float(VisualConfig.DEFAULT_INNER_RADIUS)
        self.target_opacity = 180
        self.current_opacity = 180.0
        
        # Gradient colors (default to Jarvis theme)
        self.gradient = VisualConfig.JARVIS_GRADIENT
        self.color_start = self.gradient['start']
        self.color_end = self.gradient['end']
        self.gradient_rotation = 0.0
        
        # Animation parameters
        self.animation_speed = VisualConfig.ANIMATION_SMOOTHING
        self.pulse_frequency = 2.0  # Hz
        self.breathing_frequency = VisualConfig.BREATHING_RATE
        self.gradient_rotation_speed = VisualConfig.GRADIENT_ROTATION_SPEED
        
        # Performance optimization: Pre-computed surfaces cache
        self.surface_cache = {}
        self.cache_max_size = 10
        self.last_cache_key = None
    
    def lerp(self, start, end, factor):
        """Linear interpolation between start and end values"""
        return start + (end - start) * factor
    
    def update_state(self, audio_analysis):
        """Update ring state based on audio analysis"""
        if audio_analysis['is_speech']:
            self.current_state = "speaking"
            self.transition_to_speaking(audio_analysis)
        else:
            self.current_state = "idle"
            self.transition_to_idle()
    
    def transition_to_speaking(self, audio_analysis):
        """Transition to speaking state with dynamic scaling"""
        # Dynamic scaling based on audio levels
        volume_multiplier = min(3.0, audio_analysis['rms'] * 100)
        self.target_outer_radius = VisualConfig.DEFAULT_OUTER_RADIUS + (volume_multiplier * 40)
        self.target_inner_radius = VisualConfig.DEFAULT_INNER_RADIUS + (volume_multiplier * 20)
        self.target_opacity = min(255, 180 + (volume_multiplier * 75))
        
        # Increase gradient rotation speed during speech
        voice_intensity = min(1.0, audio_analysis['voice_energy'])
        self.gradient_rotation_speed = VisualConfig.GRADIENT_ROTATION_SPEED + (voice_intensity * 2.0)
    
    def transition_to_idle(self):
        """Transition to idle state"""
        self.target_outer_radius = VisualConfig.DEFAULT_OUTER_RADIUS
        self.target_inner_radius = VisualConfig.DEFAULT_INNER_RADIUS
        self.target_opacity = 180
        self.gradient_rotation_speed = VisualConfig.GRADIENT_ROTATION_SPEED
    
    def draw_ring_segment(self, surface, center, outer_radius, inner_radius, angle, color):
        """Draw a single segment of the ring"""
        angle_rad = math.radians(angle)
        
        # Calculate segment points
        outer_x = center[0] + outer_radius * math.cos(angle_rad)
        outer_y = center[1] + outer_radius * math.sin(angle_rad)
        inner_x = center[0] + inner_radius * math.cos(angle_rad)
        inner_y = center[1] + inner_radius * math.sin(angle_rad)
        
        # Draw line from inner to outer radius
        pygame.draw.line(surface, color, (inner_x, inner_y), (outer_x, outer_y), 2)
    
    def draw_gradient_ring(self, center, outer_radius, inner_radius, color_start, color_end, rotation, opacity):
        """Optimized ring rendering with surface caching and reduced operations"""
        # Create cache key based on rounded values to improve cache hits
        cache_key = (
            int(outer_radius / 5) * 5,  # Round to nearest 5
            int(inner_radius / 5) * 5,
            int(rotation / 10) * 10,    # Round to nearest 10 degrees
            int(opacity / 20) * 20,     # Round to nearest 20 opacity
            color_start, color_end
        )
        
        # Check cache first
        if cache_key in self.surface_cache and cache_key == self.last_cache_key:
            cached_surface = self.surface_cache[cache_key]
            self.screen.blit(cached_surface, (center[0] - cached_surface.get_width()//2, 
                                            center[1] - cached_surface.get_height()//2))
            return
        
        # Ring thickness
        ring_thickness = outer_radius - inner_radius
        
        # Create surface for the gradient ring - smaller size for performance
        ring_size = int(outer_radius * 2.2)  # Reduced from 2.5
        ring_surface = pygame.Surface((ring_size, ring_size), pygame.SRCALPHA)
        ring_center = (ring_size // 2, ring_size // 2)
        
        # Reduced segments for better performance
        num_segments = 60  # Reduced from 120
        
        for i in range(num_segments):
            angle = (i * 360 / num_segments + rotation) % 360
            
            # Simplified gradient calculation
            t = (angle / 360.0) * 2 * math.pi
            gradient_factor = (math.sin(t) + 1) / 2
            
            # Interpolate between colors
            r = int(color_start[0] + (color_end[0] - color_start[0]) * gradient_factor)
            g = int(color_start[1] + (color_end[1] - color_start[1]) * gradient_factor)
            b = int(color_start[2] + (color_end[2] - color_start[2]) * gradient_factor)
            
            # Draw arc segment
            segment_width = 360 / num_segments
            start_angle = math.radians(angle - segment_width/2)
            end_angle = math.radians(angle + segment_width/2)
            
            arc_rect = pygame.Rect(
                ring_center[0] - outer_radius,
                ring_center[1] - outer_radius,
                outer_radius * 2,
                outer_radius * 2
            )
            
            pygame.draw.arc(ring_surface, (r, g, b), arc_rect,
                          start_angle, end_angle, int(ring_thickness))
        
        # Simplified glow effect - only one layer for performance
        glow_size = (int(ring_size * 1.3), int(ring_size * 1.3))
        glow_surface = pygame.transform.smoothscale(ring_surface, glow_size)
        
        # Reduced blur radius for performance
        glow_surface = pygame.transform.gaussian_blur(glow_surface, 8)
        glow_surface.set_alpha(int(opacity * 0.3))
        
        # Create final composite surface
        final_size = max(glow_size)
        final_surface = pygame.Surface((final_size, final_size), pygame.SRCALPHA)
        
        # Draw glow
        glow_center = (final_size // 2, final_size // 2)
        final_surface.blit(glow_surface, (glow_center[0] - glow_size[0]//2, 
                                        glow_center[1] - glow_size[1]//2))
        
        # Draw main ring
        ring_surface.set_alpha(int(opacity * 0.9))
        final_surface.blit(ring_surface, (glow_center[0] - ring_size//2, 
                                        glow_center[1] - ring_size//2))
        
        # Cache the result
        if len(self.surface_cache) >= self.cache_max_size:
            # Remove oldest cache entry
            self.surface_cache.clear()
        
        self.surface_cache[cache_key] = final_surface
        self.last_cache_key = cache_key
        
        # Draw to screen
        self.screen.blit(final_surface, (center[0] - final_size//2, center[1] - final_size//2))
        
        # Add center circle
        center_circle_radius = int(inner_radius * 0.95)
        pygame.draw.circle(self.screen, (255, 255, 255), center, center_circle_radius, 2)
    
    def render(self, delta_time):
        """Render the ring with current state"""
        # Smooth interpolation to target values
        self.current_outer_radius = self.lerp(
            self.current_outer_radius, self.target_outer_radius, 
            self.animation_speed * delta_time * 60
        )
        self.current_inner_radius = self.lerp(
            self.current_inner_radius, self.target_inner_radius,
            self.animation_speed * delta_time * 60
        )
        self.current_opacity = self.lerp(
            self.current_opacity, self.target_opacity,
            self.animation_speed * delta_time * 60
        )
        
        # Update gradient rotation
        self.gradient_rotation += self.gradient_rotation_speed * delta_time * 60
        if self.gradient_rotation >= 360:
            self.gradient_rotation -= 360
        
        # Apply breathing/pulsing effect
        time_factor = time.time()
        if self.current_state == "idle":
            breathing_offset = math.sin(time_factor * self.breathing_frequency * 2 * math.pi) * 8
            render_outer_radius = self.current_outer_radius + breathing_offset
            render_inner_radius = self.current_inner_radius + breathing_offset * 0.5
            opacity_offset = math.sin(time_factor * self.breathing_frequency * 2 * math.pi) * 30
            render_opacity = max(0, self.current_opacity + opacity_offset)
        else:
            pulse_offset = math.sin(time_factor * self.pulse_frequency * 2 * math.pi) * 12
            render_outer_radius = self.current_outer_radius + pulse_offset
            render_inner_radius = self.current_inner_radius + pulse_offset * 0.6
            render_opacity = self.current_opacity
        
        # Render gradient ring
        self.draw_gradient_ring(
            self.center, render_outer_radius, render_inner_radius,
            self.color_start, self.color_end, self.gradient_rotation,
            render_opacity
        )


class JarvisVisual:
    """Main application controller for the Jarvis visual interface"""
    
    def __init__(self, width=800, height=600, fullscreen=False):
        # Initialize pygame
        pygame.init()
        
        # Set up display
        if fullscreen:
            self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            self.screen = pygame.display.set_mode((width, height))
        
        pygame.display.set_caption("Jarvis Visual Interface")
        
        # Initialize components
        self.audio_monitor = AudioMonitor()
        self.ring_renderer = RingRenderer(self.screen)
        self.particle_system = ParticleSystem()
        
        # Application state
        self.running = False
        self.clock = pygame.time.Clock()
        self.fps = 30  # Reduced from 60 for performance
        
        # Background color (dark for better ring visibility)
        self.bg_color = (10, 10, 20)
    
    def handle_events(self):
        """Handle pygame events"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE or event.key == pygame.K_q:
                    self.running = False
                elif event.key == pygame.K_SPACE:
                    # Toggle between themes for testing
                    if self.ring_renderer.gradient == VisualConfig.JARVIS_GRADIENT:
                        self.ring_renderer.gradient = VisualConfig.IRON_MAN_GRADIENT
                    elif self.ring_renderer.gradient == VisualConfig.IRON_MAN_GRADIENT:
                        self.ring_renderer.gradient = VisualConfig.MATRIX_GRADIENT
                    else:
                        self.ring_renderer.gradient = VisualConfig.JARVIS_GRADIENT
                    
                    self.ring_renderer.color_start = self.ring_renderer.gradient['start']
                    self.ring_renderer.color_end = self.ring_renderer.gradient['end']
                    print(f"Switched to theme: {self.ring_renderer.gradient}")
        
        # Also check for Ctrl+C in a different way
        keys = pygame.key.get_pressed()
        if keys[pygame.K_LCTRL] and keys[pygame.K_c]:
            self.running = False
    
    def update(self, delta_time):
        """Update application state"""
        # Get latest audio analysis
        audio_analysis = self.audio_monitor.get_latest_analysis()
        
        # Update ring renderer
        self.ring_renderer.update_state(audio_analysis)
        
        # Update particle system
        self.particle_system.update(delta_time)
        
        # Emit particles based on audio and ring state
        if VisualConfig.ENABLE_PARTICLES:
            audio_intensity = audio_analysis['rms'] * 10  # Scale for particle emission
            self.particle_system.emit_particles(
                self.ring_renderer.center,
                self.ring_renderer.current_outer_radius,
                self.ring_renderer.current_inner_radius,
                audio_intensity,
                self.ring_renderer.gradient_rotation
            )
    
    def render(self, delta_time):
        """Render the visual interface"""
        # Clear screen
        self.screen.fill(self.bg_color)
        
        # Render particles (behind ring)
        if VisualConfig.ENABLE_PARTICLES:
            self.particle_system.render(self.screen)
        
        # Render ring
        self.ring_renderer.render(delta_time)
        
        # Add a small center dot for reference
        pygame.draw.circle(self.screen, (255, 255, 255), self.ring_renderer.center, 3)
        
        # Update display
        pygame.display.flip()
    
    def run(self):
        """Main application loop"""
        print("Starting Jarvis Visual Interface...")
        
        # Start audio monitoring
        if not self.audio_monitor.start_monitoring():
            print("Failed to start audio monitoring - running in visual-only mode")
        
        self.running = True
        last_time = time.time()
        
        try:
            while self.running:
                current_time = time.time()
                delta_time = current_time - last_time
                last_time = current_time
                
                # Handle events
                self.handle_events()
                
                # Update
                self.update(delta_time)
                
                # Render
                self.render(delta_time)
                
                # Control frame rate
                self.clock.tick(self.fps)
                
        except KeyboardInterrupt:
            print("\nShutting down...")
        finally:
            self.cleanup()
    
    def cleanup(self):
        """Clean up resources"""
        self.audio_monitor.stop_monitoring()
        pygame.quit()


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description='Jarvis Visual Interface')
    parser.add_argument('--fullscreen', action='store_true', help='Run in fullscreen mode')
    parser.add_argument('--width', type=int, default=800, help='Window width')
    parser.add_argument('--height', type=int, default=600, help='Window height')
    parser.add_argument('--theme', choices=['jarvis', 'ironman', 'matrix'], default='jarvis',
                       help='Color theme')
    
    args = parser.parse_args()
    
    # Create and run application
    app = JarvisVisual(args.width, args.height, args.fullscreen)
    
    # Set theme
    if args.theme == 'ironman':
        app.ring_renderer.gradient = VisualConfig.IRON_MAN_GRADIENT
    elif args.theme == 'matrix':
        app.ring_renderer.gradient = VisualConfig.MATRIX_GRADIENT
    else:
        app.ring_renderer.gradient = VisualConfig.JARVIS_GRADIENT
    
    app.ring_renderer.color_start = app.ring_renderer.gradient['start']
    app.ring_renderer.color_end = app.ring_renderer.gradient['end']
    
    app.run()


if __name__ == "__main__":
    main()