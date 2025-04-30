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

# since everything's async, need special input function
async def async_input(prompt: str) -> str:
    print() # damn async
    print(prompt, end='', flush=True)
    return await asyncio.to_thread(input, '')

async def converse(model, stt, timeout=2):
    # initial call of model (since calling converse the first time, obviously you wanna talk, so this doesnt need
    # to be in a loop)
    user_input = await stt.receive()
    model.ask(user_input)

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