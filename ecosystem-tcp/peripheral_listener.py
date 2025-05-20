import logging
import asyncio
import argparse
import socket
import sounddevice as sd
import time
import threading

from classes.ListenerClassPeripherals import Listener
from classes.Config import Config

# logging
logging.getLogger("accelerate").setLevel(logging.WARNING)
logging.getLogger("transformers").setLevel(logging.WARNING)
logging.getLogger("ENV").setLevel(logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)

# when wake word is heard, stream audio to the server over TCP (fast, straightforward, fast)
def stream_audio_to_server(server_ip, server_port, samplerate=16000, blocksize=3200, device=None):
    # when listen is called, establish a connection (first to establish the connection is probably the 
    # closest device)
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    # this is blocking: it'll wait for a connection
    sock.connect((server_ip, server_port))
    print(f"[PI] Connected to {server_ip}:{server_port}, streaming audio...")

    sending_audio = False  # start paused

    def callback(indata, frames, time_info, status):
        nonlocal sending_audio
        if sending_audio:
            print(f"[PI] Sending audio chunk of {len(indata)} bytes")
            try:
                sock.sendall(indata.tobytes())
            except Exception as e:
                print(f"[PI] Connection lost: {e}")
                raise sd.CallbackStop()
        else:
            print("[PI] Audio callback skipped due to PAUSE")

    def listen_for_control():
        nonlocal sending_audio
        while True:
            try:
                data = sock.recv(1024)
                if data == b'p':
                    print("[PI] Received PAUSE")
                    sending_audio = False
                elif data == b'r':
                    print("[PI] Received RESUME")
                    sending_audio = True
            except Exception as e:
                print(f"[PI] Control recv error: {e}")
                break

    # run the job that listens for "pause" and "resume" in the background
    threading.Thread(target=listen_for_control, daemon=True).start()

    # send the audio 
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
                time.sleep(1)  # keep the stream open
    except KeyboardInterrupt:
        print("\n[PI] Stopped by user.")
    # this is going to be replaced eventually by a "continue on until server listener said stop"
    finally:
        sock.close()
        print("[PI] Exiting audio stream loop. Socket may be closed by server.")

# where the magic happens
async def main():
    # extract the command line args
    parser = argparse.ArgumentParser()
    parser.add_argument("--pid", type=str, required=True)
    parser.add_argument("--vid", type=str, required=True)
    args = parser.parse_args()
    pid = args.pid
    vid = args.vid

    # get the main server's IP
    conf = Config()
    server_ip = conf.get_key("PERIPHERALS_CONFIG", "jarvis_ip")
    server_port = int(conf.get_key("PERIPHERALS_CONFIG", "jarvis_port"))

    listener = Listener(pid=pid, vid=vid)
    listener.on_detect_function = lambda: stream_audio_to_server(server_ip=server_ip, server_port=server_port, device=listener.device_index)

    # game loop:
    try:
        await listener.listen()
    finally:
        listener.cleanup()

if __name__ == "__main__":
    asyncio.run(main())