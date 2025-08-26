from transformers import utils
from websockets import serve
from classes.ModelsClassOpenAI import ConversationalModel
import logging
import asyncio
import json

# logging
logging.getLogger("accelerate").setLevel(logging.WARNING)
logging.getLogger("transformers").setLevel(logging.WARNING)
logging.getLogger("ENV").setLevel(logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)
utils.logging.set_verbosity_error()

# track client types per websocket connection
client_types = {}

# track visual sync clients
visual_sync_clients = set()

# events
memory_clear_event = asyncio.Event()

# clear his memory so he doesn't remember forever
async def memory_clear_worker():
    while True:
        try:
            # wait for event to be set OR timeout after 6 hours
            await asyncio.wait_for(memory_clear_event.wait(), timeout=21600)
            memory_clear_event.clear()  # reset event
        except asyncio.TimeoutError:
            conversational_model.clear_memory()
            print("[SERVER]: Model memory cleared due to 6 hours of inactivity.")

# converse
async def converse(user_input, websocket, client_type="audio"):
    memory_clear_event.set()  # reset timer
    
    # Check for termination signal from STT
    if user_input == "TERMINATE_WITH_ACKNOWLEDGMENT":
        print("[SERVER]: Termination signal received, responding with acknowledgment")
        conversational_model.tts_client.play_specified_audio("understood sir")
        conversational_model.tts_client.wait_until_done()
        await websocket.send('{"status": "terminated"}')
        return
    
    response_text = conversational_model.ask(user_input, client_type=client_type)
    await websocket.send(response_text)
    await websocket.send('{"status": "complete"}')

### Websocket Stuff
async def input_builder(websocket):
    full_transmission = ""
    client_type = "audio"  # default to audio for backward compatibility
    first_message = True
    
    # same thing as a "while True: .recv()" but more graceful
    async for text in websocket:
        print(f"[SERVER]: received: {text}")
        
        # Handle client type identification on first message
        if first_message and text.startswith("CLIENT_TYPE:"):
            client_type = text.split(":", 1)[1].strip()
            client_types[websocket] = client_type
            print(f"[SERVER]: Client identified as type: {client_type}")
            first_message = False
            continue
        
        # Handle visual sync client identification
        if first_message and text.strip() == "VISUAL_SYNC_CLIENT":
            visual_sync_clients.add(websocket)
            print(f"[VISUAL_SYNC]: Client connected, total clients: {len(visual_sync_clients)}")
            try:
                # Keep connection alive and handle any incoming messages
                async for message in websocket:
                    print(f"[VISUAL_SYNC]: Received message: {message}")
            except Exception as e:
                print(f"[VISUAL_SYNC]: Client error: {e}")
            finally:
                visual_sync_clients.discard(websocket)
                print(f"[VISUAL_SYNC]: Client disconnected, total clients: {len(visual_sync_clients)}")
            return
        
        first_message = False
        
        if text.strip() == "__END_OF_TRANSMISSION__":
            print("[SERVER]: received END, passing to model")
            current_client_type = client_types.get(websocket, client_type)
            await converse(user_input=full_transmission, websocket=websocket, client_type=current_client_type)
            full_transmission = ""
        else:
            full_transmission += text
    
    # Clean up client type tracking when connection closes
    if websocket in client_types:
        del client_types[websocket]

# Broadcast TTS events to all visual sync clients
async def broadcast_tts_event(event_data):
    """Broadcast TTS audio events to all connected visual clients"""
    if not visual_sync_clients:
        return
    
    message = json.dumps(event_data)
    # Send to all clients, removing any that have disconnected
    disconnected = set()
    
    for client in visual_sync_clients:
        try:
            await client.send(message)
        except Exception as e:
            print(f"[VISUAL_SYNC]: Failed to send to client: {e}")
            disconnected.add(client)
    
    # Remove disconnected clients
    visual_sync_clients.difference_update(disconnected)

# establish the model after the broadcast function is defined
conversational_model = ConversationalModel(visual_sync_callback=broadcast_tts_event)

# serves
async def server_func(port):
    asyncio.create_task(memory_clear_worker())
    async with serve(input_builder, "", port, ping_interval=None, ping_timeout=None) as server:
        print(f"[SERVER]: server running on port {port} with visual sync support...") 
        print(f"[SERVER]: Send 'VISUAL_SYNC_CLIENT' as first message to connect visual client")
        await server.serve_forever()

asyncio.run(server_func(8001))