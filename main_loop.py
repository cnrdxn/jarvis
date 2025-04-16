from transformers import utils
from classes.ModelsClass import ConversationalModel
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
    return await asyncio.to_thread(input, prompt)

# where the magic happens
async def main():
    conversational_model = ConversationalModel()
    await conversational_model.await_all_zone_connections()

    # game loop:
    while True:
        print()
        print()
        user_input = await async_input("what can I help you with: ")
        conversational_model.ask(user_input)
        await conversational_model.zone_health_check()

    await conversational_model.close_peripheral_connection()
    # query = input("query: ")
    # now = perf_counter()
    # print(conversational_model.query(query))
    # again = perf_counter()
    # print(again - now, "seconds")

if __name__ == "__main__":
    asyncio.run(main())