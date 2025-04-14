from transformers import AutoModelForCausalLM, AutoTokenizer, utils
from classes.ModelsClass_Websockets import ConversationalModel, InputClassificationModel
import logging
from time import perf_counter
import asyncio

logging.getLogger("accelerate").setLevel(logging.WARNING)
logging.getLogger("transformers").setLevel(logging.WARNING)
logging.getLogger("ENV").setLevel(logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)
utils.logging.set_verbosity_error()

async def async_input(prompt: str) -> str:
    return await asyncio.to_thread(input, prompt)

async def main():# the conversational model & its functions
    conversational_model = ConversationalModel()
    await conversational_model.await_peripheral_connection()
    input_classification_model = InputClassificationModel()

    # game loop:
    while True:
        print()
        print()
        user_input = await async_input("what can I help you with: ")
        conversational_model.ask(user_input)

    await conversational_model.close_peripheral_connection()
    # query = input("query: ")
    # now = perf_counter()
    # print(conversational_model.query(query))
    # again = perf_counter()
    # print(again - now, "seconds")

if __name__ == "__main__":
    asyncio.run(main())