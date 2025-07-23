from transformers import utils
from websockets import serve
from classes.ModelsClassOpenAI import ConversationalModel
import logging
import asyncio

# logging
logging.getLogger("accelerate").setLevel(logging.WARNING)
logging.getLogger("transformers").setLevel(logging.WARNING)
logging.getLogger("ENV").setLevel(logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)
utils.logging.set_verbosity_error()

# establish the model outside the loop 
conversational_model = ConversationalModel()
memory_clear_event = asyncio.Event()

# track client types per websocket connection
client_types = {}

# clear his memory so he doesn't remember forever
async def memory_clear_worker():
    while True:
        try:
            # wait for event to be set OR timeout after 5 minutes
            await asyncio.wait_for(memory_clear_event.wait(), timeout=1800)
            memory_clear_event.clear()  # reset event
        except asyncio.TimeoutError:
            conversational_model.clear_memory()
            print("[SERVER]: Model memory cleared due to 5 minutes of inactivity.")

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

# serves
async def server_func(port):
    asyncio.create_task(memory_clear_worker())
    async with serve(input_builder, "", port, ping_interval=None, ping_timeout=None) as server:
        print(f"[SERVER]: server running on port {port}...") 
        await server.serve_forever()

asyncio.run(server_func(8001))