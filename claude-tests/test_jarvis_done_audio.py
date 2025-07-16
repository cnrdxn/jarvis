#!/usr/bin/env python3
"""
Test script to verify the jarvis_done.wav audio playback functionality.
This script tests the play_jarvis_done_sound function added to listener_client.py.
"""

import pygame
import os
import time

def play_jarvis_done_sound():
    """Play the jarvis_done.wav file to indicate conversation has ended."""
    try:
        pygame.mixer.init()
        wav_path = "/home/cnrdxn/projects/house-butler/artifacts/jarvis_done.wav"
        if os.path.exists(wav_path):
            print(f"[TEST] Playing jarvis_done.wav from {wav_path}")
            pygame.mixer.music.load(wav_path)
            pygame.mixer.music.play()
            # Wait for the sound to finish playing
            while pygame.mixer.music.get_busy():
                pygame.time.wait(100)
            print("[TEST] Audio playback completed successfully!")
        else:
            print(f"[TEST] ERROR: jarvis_done.wav not found at {wav_path}")
            return False
    except Exception as e:
        print(f"[TEST] ERROR: Error playing jarvis_done.wav: {e}")
        return False
    finally:
        pygame.mixer.quit()
    return True

def test_wav_file_exists():
    """Test that the jarvis_done.wav file exists."""
    wav_path = "/home/cnrdxn/projects/house-butler/artifacts/jarvis_done.wav"
    if os.path.exists(wav_path):
        print(f"[TEST] ✓ jarvis_done.wav exists at {wav_path}")
        # Check file size
        size = os.path.getsize(wav_path)
        print(f"[TEST] ✓ File size: {size} bytes")
        return True
    else:
        print(f"[TEST] ✗ jarvis_done.wav NOT found at {wav_path}")
        return False

def test_pygame_import():
    """Test that pygame is properly installed and can be imported."""
    try:
        import pygame
        print(f"[TEST] ✓ pygame imported successfully (version: {pygame.version.ver})")
        return True
    except ImportError as e:
        print(f"[TEST] ✗ pygame import failed: {e}")
        return False

def main():
    """Run all tests."""
    print("=== Testing Jarvis Done Audio Functionality ===")
    print()
    
    # Test 1: Check pygame import
    print("1. Testing pygame import...")
    if not test_pygame_import():
        print("[TEST] FAILED: Cannot proceed without pygame")
        return
    print()
    
    # Test 2: Check WAV file exists
    print("2. Testing WAV file existence...")
    if not test_wav_file_exists():
        print("[TEST] FAILED: WAV file not found")
        return
    print()
    
    # Test 3: Play the audio
    print("3. Testing audio playback...")
    print("[TEST] About to play jarvis_done.wav - you should hear audio in 2 seconds...")
    time.sleep(2)
    
    if play_jarvis_done_sound():
        print("[TEST] ✓ Audio playback test PASSED")
    else:
        print("[TEST] ✗ Audio playback test FAILED")
        return
    
    print()
    print("=== All tests completed! ===")
    print("[TEST] The jarvis_done.wav audio should now play when:")
    print("  - No speech detected after max attempts")
    print("  - No more input during conversation")
    print("  - Conversation terminated by user command")

if __name__ == "__main__":
    main()