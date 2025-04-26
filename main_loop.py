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

async def ask_model(model):
    user_input = await async_input("what can I help you with: ")
    model.ask(user_input)

async def converse(model, timeout=2):
    # initial call of model (since calling converse the first time, obviously you wanna talk)
    await ask_model(model)

    # waiting for audio (will be replaced later with actually waiting for audio)
    while True:
        try:
            await asyncio.wait_for(async_input("Audio? "), timeout=timeout)
            await ask_model(model)
        except asyncio.TimeoutError:
            print("No audio received")
            return

# where the magic happens
async def main():
    conversational_model = ConversationalModel()
    conversational_model.ask("Greet me")
    listener = Listener(pid="328f", vid="1930", on_detect_function=lambda: converse(conversational_model))

    # game loop:
    try:
        await listener.listen()
    finally:
        listener.cleanup()

if __name__ == "__main__":
    asyncio.run(main())