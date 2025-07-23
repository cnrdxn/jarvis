import asyncio
import websockets
import json
import logging

# logging
logging.getLogger("accelerate").setLevel(logging.WARNING)
logging.getLogger("transformers").setLevel(logging.WARNING)
logging.getLogger("ENV").setLevel(logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)

async def async_input(prompt: str) -> str:
    return await asyncio.to_thread(input, prompt)

async def wait_for_done(websocket):
    async for message in websocket:
        try:
            data = json.loads(message)
            if data.get("status") == "complete":
                return
        except json.JSONDecodeError:
            # This is Jarvis's text response, not JSON status
            print(f"[JARVIS]: {message}")
            continue

async def wait_for_done_or_timeout(websocket, timeout_seconds=300):
    # create two tasks: one that waits for wait_for_done, the other that waits for a timeout
    # see which one finishes first
    done_task = asyncio.create_task(wait_for_done(websocket))
    timeout_task = asyncio.create_task(asyncio.sleep(timeout_seconds))

    # wait for first one to complete
    done, _ = await asyncio.wait(
        [done_task, timeout_task],
        return_when=asyncio.FIRST_COMPLETED
    )

    # if jarvis didn't ping back in 5 minutes, either he is taking a looooooong time to talk or there's an error
    if timeout_task in done:
        raise TimeoutError("[MANUAL CLIENT] did not receive ping back from model for 5 minutes. Assuming connection is dead.")

    timeout_task.cancel()
    return

async def manual_conversation(port=8001):
    uri = f"ws://localhost:{port}"
    
    try:
        async with websockets.connect(uri, ping_interval=None, ping_timeout=None) as websocket:
            # Send client type identification
            await websocket.send("CLIENT_TYPE:text")
            print("[MANUAL CLIENT] Connected! You can now chat with Jarvis.")
            
            while True:
                user_input = await async_input("\ninput: ")
                
                if user_input.lower().strip() in ['quit', 'exit']:
                    print("[MANUAL CLIENT] Goodbye!")
                    break
                
                if not user_input.strip():
                    continue
                
                print("[MANUAL CLIENT] Sending to Jarvis...")
                await websocket.send(user_input)
                # signal end of transmission (required by brain.py protocol)
                await websocket.send("__END_OF_TRANSMISSION__")
                
                try:
                    await wait_for_done_or_timeout(websocket)
                    print("[MANUAL CLIENT] Jarvis finished responding.")
                except TimeoutError as e:
                    print(f"[MANUAL CLIENT] Error: {e}")
                    break
                    
    except ConnectionRefusedError:
        print("[MANUAL CLIENT] Error: Could not connect to Jarvis brain. Make sure brain.py is running on port 8001.")
    except KeyboardInterrupt:
        print("\n[MANUAL CLIENT] Interrupted by user. Goodbye!")
    except Exception as e:
        print(f"[MANUAL CLIENT] Unexpected error: {e}")

if __name__ == "__main__":
    asyncio.run(manual_conversation())