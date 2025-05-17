import asyncio
from classes.ModelsClassOpenAI import ConversationalModel

memory_clear_event = asyncio.Event()

async def async_input(prompt: str) -> str:
    print() # damn async
    print(prompt, end='', flush=True)
    return await asyncio.to_thread(input, '')

async def converse(model):
    # initial call of model (since calling converse the first time, obviously you wanna talk, so this doesnt need
    # to be in a loop)
    user_input = await async_input("input: ")
    model.ask(user_input)

    # waiting for audio via listen_for_follow_up, which will ping receive when hearing audio
    while True:
        user_input = await async_input("input: ")
        if not user_input:
            print("[CONVERSE] No more input. Ending conversation.")
            break
        model.ask(user_input)

# where the magic happens
async def main():
    # establish model
    conversational_model = ConversationalModel()

    while True:
        await converse(conversational_model)

if __name__ == "__main__":
    asyncio.run(main())