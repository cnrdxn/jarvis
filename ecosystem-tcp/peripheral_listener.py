from transformers import utils
import logging
import asyncio
import websockets
import json
import argparse
import socket
import sounddevice as sd

from classes.STTClassWebsockets import STTServer
from classes.ListenerClass import Listener
from classes.Config import Config

# logging
logging.getLogger("accelerate").setLevel(logging.WARNING)
logging.getLogger("transformers").setLevel(logging.WARNING)
logging.getLogger("ENV").setLevel(logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)
utils.logging.set_verbosity_error()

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

async def async_input(prompt: str) -> str:
    return await asyncio.to_thread(input, prompt)

async def wait_for_done(websocket, client_name):
    async for message in websocket:
        print(f"[CLIENT \"{client_name}\"]: received {message} from server after transmission")
        try:
            data = json.loads(message)
            if data.get("status") == "complete":
                return
        except json.JSONDecodeError as e:
            print("[CLIENT \"{client_name}\"]: received a non expected value, erroring out")
            raise e

async def wait_for_done_or_timeout(websocket, client_name, timeout_seconds=300):
    # create two tasks: one that waits for wait_for_done, the other that wait's for a timeout
    # see which one finishes first
    done_task = asyncio.create_task(wait_for_done(websocket, client_name))
    timeout_task = asyncio.create_task(asyncio.sleep(300))

    # Wait for first one to complete
    done, _ = await asyncio.wait(
        [done_task, timeout_task],
        return_when=asyncio.FIRST_COMPLETED
    )

    # if jarvis didn't ping back in 5 minutes, either he is taking a looooooong time to talk or there's an error
    if timeout_task in done:
        raise TimeoutError(f"[CLIENT \"{client_name}\"] did not recieve ping back from model for 5 minutes. Assuming connection is dead.")

    timeout_task.cancel()
    return 

async def wait_for_and_send_input(port, client_name, stt):
    uri = f"ws://localhost:{port}"
    async with websockets.connect(uri, ping_interval=None, ping_timeout=None) as websocket:
        user_input = await stt.receive()
        while not user_input:
            user_input = await stt.receive()
        await websocket.send(user_input)
        await websocket.send("__END_OF_TRANSMISSION__")
        await wait_for_done_or_timeout(websocket, client_name)

        # waiting for audio via listen_for_follow_up, which will ping receive when hearing audio
        while True:
            user_input = await stt.receive()
            if not user_input:
                print("[CONVERSE] No more input. Ending conversation.")
                break

            print(f"[CONVERSE] received and sending: {user_input}")
            await websocket.send(user_input)
            await websocket.send("__END_OF_TRANSMISSION__")
            await wait_for_done_or_timeout(websocket, client_name)

def stream_audio_to_server(server_ip, server_port, samplerate=16000, blocksize=3200, device=None):
    # when listen is called, establish a connection (first to establish the connection is probably the 
    # closest device)
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    # this is blocking: it'll wait for a connection
    sock.connect((server_ip, server_port))
    print(f"[PI] Connected to {server_ip}:{server_port}, streaming audio...")

    def callback(indata, frames, time_info, status):
        try:
            sock.sendall(indata.tobytes())
        except Exception as e:
            print(f"[PI] Connection lost: {e}")
            raise sd.CallbackStop()

    try:
        with sd.InputStream(
            samplerate=samplerate,
            channels=1,
            dtype="int16",
            blocksize=blocksize,
            callback=callback,
            device=device
        ):
            print("[PI] Mic open. Press Ctrl+C to stop.")
            while True:
                pass  # keep the stream open
    except KeyboardInterrupt:
        print("\n[PI] Stopped by user.")
    # this is going to be replaced eventually by a "continue on until server listener said stop"
    finally:
        sock.close()
        print("[PI] Connection closed.")

# where the magic happens
async def main():
    # get the main server's IP
    conf = Config()
    server_ip = conf.get_key("PERIPHERALS_CONFIG", "jarvis_ip")
    server_port = conf.get_key("PERIPHERALS_CONFIG", "8765")

    listener = Listener(pid=pid, vid=vid)
    listener.on_detect_function = lambda: stream_audio_to_server(server_ip=server_ip, server_port=server_port, device=listener.device_index)

    # game loop:
    try:
        await listener.listen()
    finally:
        listener.cleanup()


if __name__ == "__main__":
    asyncio.run(main())