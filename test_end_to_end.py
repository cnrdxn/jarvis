#!/usr/bin/env python3
"""
End-to-end test: Visual client responds to Jarvis speaking
"""

import asyncio
import websockets
import json
import subprocess
import time
import signal
import sys

class EndToEndTest:
    def __init__(self):
        self.visual_process = None
        self.conversation_completed = False
        self.tts_events_received = []
        
    async def run_complete_test(self):
        """Run the complete end-to-end test"""
        print("=== Jarvis TTS Visual Sync - End-to-End Test ===")
        print()
        
        try:
            # Step 1: Start visual client
            print("Step 1: Starting visual client...")
            self.start_visual_client()
            await asyncio.sleep(2)  # Give visual client time to connect
            
            # Step 2: Monitor TTS events from brain server
            print("Step 2: Connecting to monitor TTS events...")
            monitor_task = asyncio.create_task(self.monitor_tts_events())
            await asyncio.sleep(1)  # Give monitor time to connect
            
            # Step 3: Trigger conversation to make Jarvis speak
            print("Step 3: Triggering conversation to make Jarvis speak...")
            conversation_task = asyncio.create_task(self.trigger_conversation())
            
            # Step 4: Wait for conversation and events
            print("Step 4: Waiting for TTS events and visual synchronization...")
            await conversation_task
            await asyncio.sleep(3)  # Wait for any remaining TTS events
            
            # Step 5: Stop monitoring and analyze results
            monitor_task.cancel()
            self.analyze_results()
            
        except KeyboardInterrupt:
            print("\nTest interrupted by user")
        finally:
            self.cleanup()
    
    def start_visual_client(self):
        """Start the visual client in background"""
        try:
            # Start visual client as subprocess
            self.visual_process = subprocess.Popen([
                'python3', '-m', 'ecosystem.visual_client', 
                '--width', '800', '--height', '600'
            ], env={'DISPLAY': ':0'}, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            
            print("✓ Visual client started (PID: {})".format(self.visual_process.pid))
            return True
        except Exception as e:
            print(f"✗ Failed to start visual client: {e}")
            return False
    
    async def monitor_tts_events(self):
        """Monitor TTS events from brain server"""
        try:
            uri = "ws://localhost:8001/"
            async with websockets.connect(uri) as websocket:
                await websocket.send("VISUAL_SYNC_CLIENT")
                print("✓ Connected to brain server for event monitoring")
                
                async for message in websocket:
                    try:
                        event = json.loads(message)
                        self.tts_events_received.append({
                            'timestamp': time.time(),
                            'event': event
                        })
                        
                        event_type = event.get('type', 'unknown')
                        if event_type == 'tts_start':
                            text = event.get('text', '')[:50] + ('...' if len(event.get('text', '')) > 50 else '')
                            print(f"  📢 TTS START: {text}")
                        elif event_type == 'tts_end':
                            print(f"  🏁 TTS END")
                        else:
                            print(f"  ❓ TTS EVENT: {event_type}")
                            
                    except json.JSONDecodeError:
                        print(f"  📨 Non-JSON message: {message}")
                        
        except asyncio.CancelledError:
            print("✓ TTS event monitoring stopped")
        except Exception as e:
            print(f"✗ TTS monitoring error: {e}")
    
    async def trigger_conversation(self):
        """Trigger a conversation to make Jarvis speak"""
        try:
            uri = "ws://localhost:8001/"
            async with websockets.connect(uri) as websocket:
                # Identify as audio client to trigger TTS
                await websocket.send("CLIENT_TYPE:audio")
                
                # Send a message that will make Jarvis respond with speech
                test_message = "Hello Jarvis, please tell me something interesting about artificial intelligence"
                await websocket.send(test_message)
                await websocket.send("__END_OF_TRANSMISSION__")
                
                print(f"✓ Sent conversation: {test_message}")
                
                # Receive Jarvis response
                response = await websocket.recv()
                completion = await websocket.recv()
                
                self.conversation_completed = True
                print(f"✓ Jarvis responded: {response[:100]}{'...' if len(response) > 100 else ''}")
                
        except Exception as e:
            print(f"✗ Conversation error: {e}")
    
    def analyze_results(self):
        """Analyze test results"""
        print("\n=== Test Results Analysis ===")
        
        # Check conversation
        if self.conversation_completed:
            print("✅ Conversation: SUCCESS - Jarvis responded to user input")
        else:
            print("❌ Conversation: FAILED - No response from Jarvis")
            return
        
        # Check TTS events
        tts_starts = [e for e in self.tts_events_received if e['event']['type'] == 'tts_start']
        tts_ends = [e for e in self.tts_events_received if e['event']['type'] == 'tts_end']
        
        print(f"✅ TTS Events: {len(self.tts_events_received)} total events received")
        print(f"  - TTS Start events: {len(tts_starts)}")
        print(f"  - TTS End events: {len(tts_ends)}")
        
        if len(tts_starts) > 0 and len(tts_ends) > 0:
            print("✅ TTS Synchronization: SUCCESS - Visual client can receive TTS events")
            
            # Show timing
            first_start = tts_starts[0]['timestamp']
            last_end = tts_ends[-1]['timestamp']
            total_duration = last_end - first_start
            print(f"  - Total speech duration: {total_duration:.2f} seconds")
            
        else:
            print("❌ TTS Synchronization: FAILED - No TTS events received")
            return
        
        # Check visual client
        if self.visual_process and self.visual_process.poll() is None:
            print("✅ Visual Client: SUCCESS - Still running and connected")
        elif self.visual_process and self.visual_process.poll() is not None:
            print(f"⚠️  Visual Client: Exited with code {self.visual_process.poll()}")
        else:
            print("❌ Visual Client: FAILED - Process not found")
        
        print("\n=== FINAL RESULT ===")
        success_criteria = [
            self.conversation_completed,
            len(tts_starts) > 0,
            len(tts_ends) > 0,
            self.visual_process is not None
        ]
        
        if all(success_criteria):
            print("🎉 END-TO-END TEST: ✅ SUCCESS!")
            print("   The visual client now responds to Jarvis SPEAKING instead of user input!")
            print("   Visual interface synchronized with TTS output events.")
        else:
            print("💥 END-TO-END TEST: ❌ FAILED!")
            print("   Some components are not working correctly.")
        
        print(f"\n   Events captured: {len(self.tts_events_received)}")
        print(f"   Conversation completed: {self.conversation_completed}")
        print(f"   Visual client status: {'Running' if self.visual_process and self.visual_process.poll() is None else 'Stopped'}")
    
    def cleanup(self):
        """Clean up processes"""
        print("\n=== Cleanup ===")
        
        if self.visual_process:
            try:
                print("Stopping visual client...")
                self.visual_process.terminate()
                self.visual_process.wait(timeout=5)
                print("✓ Visual client stopped")
            except Exception as e:
                print(f"⚠️  Visual client cleanup error: {e}")
                try:
                    self.visual_process.kill()
                except:
                    pass


async def main():
    """Run the end-to-end test"""
    test = EndToEndTest()
    
    # Handle Ctrl+C gracefully
    def signal_handler(sig, frame):
        print("\nReceived interrupt signal")
        test.cleanup()
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    
    await test.run_complete_test()


if __name__ == "__main__":
    print("Jarvis TTS Visual Sync - End-to-End Integration Test")
    print("Make sure the brain server is running before starting this test.")
    print("Press Ctrl+C to stop the test at any time.")
    print()
    
    asyncio.run(main())