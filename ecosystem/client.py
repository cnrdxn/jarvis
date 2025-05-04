from transformers import utils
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

async def converse(model, stt, timeout=2):
    # initial call of model (since calling converse the first time, obviously you wanna talk, so this doesnt need
    # to be in a loop)
    user_input = await stt.receive()

    # waiting for audio via listen_for_follow_up, which will ping receive when hearing audio
    while True:
        user_input = await stt.receive()
        if not user_input:
            print("[CONVERSE] No more input. Ending conversation.")
            break
        model.ask(user_input)

# where the magic happens
async def main():
    # establish auditory things
    stt = STT(device_index=0, model_size="base")  # Adjust device index if needed
    listener = Listener(pid="328f", vid="1930", on_detect_function=lambda: converse(conversational_model, stt))
    stt.device_index = listener.device_index

    # establish model
    conversational_model = ConversationalModel()
    conversational_model.ask("Repeat EXACTLY after me: \"Hello, sir.\"")

    # game loop:
    try:
        await listener.listen()
    finally:
        listener.cleanup()

if __name__ == "__main__":
    asyncio.run(main())