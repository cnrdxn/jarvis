from classes.ListenerClass import Listener
import argparse
import asyncio

async def wait_for_and_send_input(port, client_name, stt):
    print("woulda did stuff")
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
    stt = "boink"
    listener = Listener(pid=pid, vid=vid, on_detect_function=lambda: wait_for_and_send_input(port, client_name, stt))
    # stt.device_index = listener.device_index

    # game loop:
    try:
        await listener.listen()
    finally:
        listener.cleanup()

if __name__ == "__main__":
    asyncio.run(main())