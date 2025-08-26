#!/usr/bin/env python3
"""
Simple test - connect visual sync client first, then trigger conversation
"""

import asyncio
import websockets
import json

async def test():
    print("Connecting visual sync client...")
    try:
        uri = "ws://localhost:8001/"
        async with websockets.connect(uri) as websocket:
            await websocket.send("VISUAL_SYNC_CLIENT")
            print("✓ Visual sync client connected")
            
            # Now trigger a conversation in another client
            print("Triggering conversation...")
            asyncio.create_task(trigger_conversation())
            
            # Listen for events for 10 seconds
            try:
                while True:
                    message = await asyncio.wait_for(websocket.recv(), timeout=10)
                    try:
                        event = json.loads(message)
                        print(f"✓ Received TTS event: {event}")
                    except json.JSONDecodeError:
                        print(f"Received message: {message}")
            except asyncio.TimeoutError:
                print("No more events received")
                
    except Exception as e:
        print(f"Error: {e}")

async def trigger_conversation():
    # Wait a moment for visual client to be ready
    await asyncio.sleep(1)
    
    try:
        uri = "ws://localhost:8001/"
        async with websockets.connect(uri) as websocket:
            await websocket.send("CLIENT_TYPE:audio")
            await websocket.send("Hello Jarvis, please tell me about the weather")
            await websocket.send("__END_OF_TRANSMISSION__")
            
            # Get responses
            response = await websocket.recv()
            completion = await websocket.recv()
            print(f"Conversation response: {response[:50]}...")
            
    except Exception as e:
        print(f"Conversation error: {e}")

if __name__ == "__main__":
    asyncio.run(test())