from transformers import utils
import logging
import asyncio
import websockets
import json
import argparse

from classes.ModelsClass import ConversationalModel
from classes.ListenerClass import Listener
from classes.STTClass import STT

# logging
logging.getLogger("accelerate").setLevel(logging.WARNING)
logging.getLogger("transformers").setLevel(logging.WARNING)
logging.getLogger("ENV").setLevel(logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)
utils.logging.set_verbosity_error()

async def async_input(prompt: str) -> str:
    return await asyncio.to_thread(input, prompt)

async def wait_for_done(websocket):
    async for message in websocket:
        print(f"[CLIENT \"{client_name}\"]: received {message} from server after transmission")
        try:
            data = json.loads(message)
            if data.get("status") == "complete":
                return
        except json.JSONDecodeError as e:
            print("[CLIENT \"{client_name}\"]: received a non expected value, erroring out")
            raise e

async def wait_for_and_send_input(port, client_name):
    uri = f"ws://localhost:{port}"
    async with websockets.connect(uri) as websocket:
        while True:
            user_input = await async_input("Say something to Jarvis: ")
            await websocket.send(user_input)
            await websocket.send("__END_OF_TRANSMISSION__")

            # create two tasks: one that waits for wait_for_done, the other that wait's for a timeout
            # see which one finishes first: if it's the receiver, then everything's fine, if its the timeout,
            # that's an error
            tasks = [asyncio.create_task(wait_for_done(websocket)), asyncio.create_task(asyncio.sleep(300))]
            done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
            if tasks[1] in done:
                raise TimeoutError(f"[CLIENT \"{client_name}\"] did not receive ping back from model for 5 minutes. Assuming connection is dead.")
            tasks[1].cancel()

# where the magic happens
async def main():
    # establish all the args passed
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--client-name", type=str, required=True)
    parser.add_argument("--pid", type=str, required=True)
    parser.add_argument("--vid", type=str, required=True)
    args = parser.parse_args()

    port = args.port
    client_name = args.client_name
    pid = args.pid
    vid = args.vid

    # establish auditory things
    stt = STT(device_index=0, model_size="base")  # Adjust device index if needed
    listener = Listener(pid=pid, vid=vid, on_detect_function=lambda: wait_for_and_send_input(port, client_name))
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

parser = argparse.ArgumentParser()
parser.add_argument("--port", type=int, required=True)
parser.add_argument("--client-name", type=str, required=True)
parser.add_argument("--pid", type=str, required=True)
parser.add_argument("--vid", type=str, required=True)
args = parser.parse_args()

port = args.port
client_name = args.client_name
pid = args.pid
vid = args.vid
