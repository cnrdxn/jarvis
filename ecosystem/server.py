from transformers import utils
from websockets import serve
from classes.ModelsClass import ConversationalModel
from classes.ListenerClass import Listener
from classes.STTClass import STT
import logging
import asyncio

# logging
logging.getLogger("accelerate").setLevel(logging.WARNING)
logging.getLogger("transformers").setLevel(logging.WARNING)
logging.getLogger("ENV").setLevel(logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)
utils.logging.set_verbosity_error()

'''
1. as is done right now, the client hears the wake word, then starts transcribing. 
2. once done transcribing, it sends the a payload including the text and which mic 
   said it over the websocket to the server, who does the LLM/speaking aloud bit 
   (out of the right mic)
3. while the model is transcribing, the client enters a loop that waits endlessly 
   until the server pings *back* saying "i've finished speaking"
4. the client then transcribes the followup, which it sends back: 
     - if it sends back text, we do the dance again 
     - if it sends "" back, the model exists the exchange, pings back "im done", 
       which will trigger the client to go back to listening mode
'''

conversational_model = ConversationalModel()

# converse
async def converse(user_input, websocket):
    conversational_model.ask(user_input)
    await websocket.send('{"status": "complete"}')

### Websocket Stuff
async def input_builder(websocket):
    # same thing as a "while True: .recv()" but more graceful
    full_transmission = ""
    async for text in websocket:
        print(f"[SERVER]: received: {text}")
        if text.strip() == "__END_OF_TRANSMISSION__":
            print("[SERVER]: received END, passing to model")
            await converse(user_input=full_transmission, websocket=websocket)
        else:
            full_transmission += text

# serves
async def server_func(port):
    async with serve(input_builder, "", port, ping_interval=None, ping_timeout=None) as server:
        print(f"[SERVER]: server running on port {port}...") 
        await server.serve_forever()

asyncio.run(server_func(8001))