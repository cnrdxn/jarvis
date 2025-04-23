from transformers import utils
from classes.ModelsClass import ConversationalModel
from classes.ListenerClass import Listener
import logging
import asyncio

# logging
logging.getLogger("accelerate").setLevel(logging.WARNING)
logging.getLogger("transformers").setLevel(logging.WARNING)
logging.getLogger("ENV").setLevel(logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)
utils.logging.set_verbosity_error()

# object definition


# since everything's async, need special input function
async def async_input(prompt: str) -> str:
    return await asyncio.to_thread(input, prompt)

async def ask_model(model):
    user_input = await async_input("what can I help you with: ")
    model.ask(user_input)

# where the magic happens
async def main():
    conversational_model = ConversationalModel()
    conversational_model.ask("Greet me")
    listener = Listener(on_detect_function=lambda: ask_model(conversational_model))

    # game loop:
    try:
        await listener.listen()
    finally:
        listener.cleanup()

if __name__ == "__main__":
    asyncio.run(main())