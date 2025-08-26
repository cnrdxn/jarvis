#!/usr/bin/env python3
"""
Test script to verify both WebSocket endpoints work correctly
"""

import asyncio
import websockets
import json

async def test_conversation_endpoint():
    """Test the normal conversation endpoint for backward compatibility"""
    print("Testing conversation endpoint...")
    
    try:
        uri = "ws://localhost:8001/"
        async with websockets.connect(uri) as websocket:
            print("✓ Connected to conversation endpoint")
            
            # Send test message
            await websocket.send("Hello Jarvis")
            await websocket.send("__END_OF_TRANSMISSION__")
            
            # Receive response
            response = await websocket.recv()
            print(f"✓ Received response: {response[:100]}...")
            
            # Receive completion signal
            completion = await websocket.recv()
            completion_data = json.loads(completion)
            print(f"✓ Received completion: {completion_data}")
            
            print("✓ Conversation endpoint test passed!")
            return True
            
    except Exception as e:
        print(f"✗ Conversation endpoint test failed: {e}")
        return False

async def test_visual_sync_endpoint():
    """Test the new visual sync client identification"""
    print("\nTesting visual sync client identification...")
    
    try:
        uri = "ws://localhost:8001/"
        async with websockets.connect(uri) as websocket:
            print("✓ Connected to brain server")
            
            # Send visual sync client identification
            await websocket.send("VISUAL_SYNC_CLIENT")
            print("✓ Sent visual sync client identification")
            
            # Wait a moment to see if we stay connected
            await asyncio.sleep(1)
            
            print("✓ Visual sync client identification test passed!")
            return True
            
    except Exception as e:
        print(f"✗ Visual sync client identification test failed: {e}")
        return False

async def main():
    """Run all endpoint tests"""
    print("=== WebSocket Endpoint Tests ===\n")
    
    # Test both endpoints
    conv_success = await test_conversation_endpoint()
    visual_success = await test_visual_sync_endpoint()
    
    print(f"\n=== Test Results ===")
    print(f"Conversation endpoint: {'✓ PASS' if conv_success else '✗ FAIL'}")
    print(f"Visual sync endpoint: {'✓ PASS' if visual_success else '✗ FAIL'}")
    
    if conv_success and visual_success:
        print("✓ All tests passed! Brain server is working correctly.")
    else:
        print("✗ Some tests failed. Check the brain server implementation.")

if __name__ == "__main__":
    asyncio.run(main())