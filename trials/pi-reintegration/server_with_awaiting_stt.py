from classes.STTClassWebsockets import STTServer
from classes.ListenerClass import Listener
import asyncio
import argparse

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

def handler_func():
    print("badoink")

async def main():
    # establish auditory things
    stt = STTServer(device_index=0) 
    listener = Listener(pid=pid, vid=vid, on_detect_function=lambda: handler_func(stt))
    stt.device_index = listener.device_index

    await stt.receive() 

if __name__ == "__main__":
    asyncio.run(main())