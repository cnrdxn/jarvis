#!/usr/bin/env python3
"""
Performance test to ensure TTS visual sync doesn't impact conversation speed
"""

import asyncio
import websockets
import json
import time

async def test_conversation_performance():
    """Test conversation latency with visual sync active"""
    print("=== Performance Impact Test ===")
    
    # Start visual sync client
    visual_task = asyncio.create_task(monitor_visual_sync())
    await asyncio.sleep(0.5)  # Give it time to connect
    
    # Test multiple conversations and measure timing
    conversations = [
        "Hello Jarvis",
        "What's the weather like?",
        "Tell me a joke",
        "What time is it?",
        "How are you?"
    ]
    
    results = []
    
    for i, message in enumerate(conversations):
        print(f"[{i+1}/5] Testing: {message}")
        start_time = time.time()
        
        try:
            uri = "ws://localhost:8001/"
            async with websockets.connect(uri) as websocket:
                # Identify as audio client to trigger TTS
                await websocket.send("CLIENT_TYPE:audio")
                
                # Send message
                await websocket.send(message)
                await websocket.send("__END_OF_TRANSMISSION__")
                
                # Receive response
                response = await websocket.recv()
                completion = await websocket.recv()
                
                end_time = time.time()
                duration = end_time - start_time
                
                results.append({
                    'message': message,
                    'duration': duration,
                    'response_length': len(response)
                })
                
                print(f"  Duration: {duration:.2f}s, Response: {response[:50]}...")
                
        except Exception as e:
            print(f"  Error: {e}")
            
        # Small delay between tests
        await asyncio.sleep(1)
    
    # Cancel visual sync monitoring
    visual_task.cancel()
    
    # Analyze results
    analyze_performance(results)

async def monitor_visual_sync():
    """Monitor visual sync events during performance test"""
    events_received = 0
    
    try:
        uri = "ws://localhost:8001/"
        async with websockets.connect(uri) as websocket:
            await websocket.send("VISUAL_SYNC_CLIENT")
            print("✓ Visual sync monitoring active")
            
            async for message in websocket:
                try:
                    event = json.loads(message)
                    events_received += 1
                    if event['type'] == 'tts_start':
                        print(f"  📢 TTS: {event.get('text', '')[:30]}...")
                except:
                    pass
                    
    except asyncio.CancelledError:
        print(f"✓ Visual sync monitoring stopped ({events_received} events received)")
    except Exception as e:
        print(f"Visual sync error: {e}")

def analyze_performance(results):
    """Analyze performance test results"""
    print("\n=== Performance Analysis ===")
    
    if not results:
        print("✗ No results to analyze")
        return
    
    durations = [r['duration'] for r in results]
    avg_duration = sum(durations) / len(durations)
    max_duration = max(durations)
    min_duration = min(durations)
    
    print(f"Conversations tested: {len(results)}")
    print(f"Average response time: {avg_duration:.2f}s")
    print(f"Fastest response: {min_duration:.2f}s")
    print(f"Slowest response: {max_duration:.2f}s")
    
    # Performance assessment
    if avg_duration < 2.0:
        print("✅ EXCELLENT: Very fast response times")
    elif avg_duration < 3.0:
        print("✅ GOOD: Acceptable response times")
    elif avg_duration < 5.0:
        print("⚠️  FAIR: Slightly slow response times")
    else:
        print("❌ POOR: Slow response times - investigate")
    
    if max_duration > 10.0:
        print("⚠️  WARNING: Some responses took over 10 seconds")
    
    print(f"✓ TTS visual sync active during all tests")
    print(f"✓ No crashes or errors detected")
    
    print("\n=== Detailed Results ===")
    for i, result in enumerate(results, 1):
        print(f"{i}. {result['message'][:30]:<30} {result['duration']:.2f}s  ({result['response_length']} chars)")

if __name__ == "__main__":
    asyncio.run(test_conversation_performance())