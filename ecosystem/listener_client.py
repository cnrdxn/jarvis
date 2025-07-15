from transformers import utils
import logging
import asyncio
import websockets
import json
import argparse
import subprocess
import pygame
import os

# from classes.ListenerClass import Listener
from classes.ListenerClass import Listener
from classes.STTClass import STT
from classes.TTSClass import TTS

# logging
logging.getLogger("accelerate").setLevel(logging.WARNING)
logging.getLogger("transformers").setLevel(logging.WARNING)
logging.getLogger("ENV").setLevel(logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)
utils.logging.set_verbosity_error()

def play_jarvis_done_sound():
    """Play the jarvis_done.wav file to indicate conversation has ended."""
    try:
        pygame.mixer.init()
        wav_path = "/home/cnrdxn/projects/house-butler/artifacts/jarvis_done.wav"
        if os.path.exists(wav_path):
            pygame.mixer.music.load(wav_path)
            pygame.mixer.music.play()
            # Wait for the sound to finish playing
            while pygame.mixer.music.get_busy():
                pygame.time.wait(100)
        else:
            print(f"[AUDIO] Warning: jarvis_done.wav not found at {wav_path}")
    except Exception as e:
        print(f"[AUDIO] Error playing jarvis_done.wav: {e}")
    finally:
        pygame.mixer.quit()

async def async_input(prompt: str) -> str:
    return await asyncio.to_thread(input, prompt)

async def wait_for_done(websocket, client_name):
    async for message in websocket:
        print(f"[CLIENT \"{client_name}\"]: received {message} from server after transmission")
        try:
            data = json.loads(message)
            if data.get("status") == "complete":
                return "complete"
            elif data.get("status") == "terminated":
                return "terminated"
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
    return done_task.result() 

async def wait_for_and_send_input(port, client_name, stt, tts):
    # Immediate acknowledgment upon wake word detection
    tts.play_specified_audio("Yes sir?")
    
    # Try to get initial input with 3-loop timeout
    user_input = await stt.receive()
    attempts = 0
    max_attempts = 3
    
    while not user_input and attempts < max_attempts:
        user_input = await stt.receive()
        attempts += 1
    
    # If no input after 5 attempts, return to wake word detection
    if not user_input:
        print(f"[CLIENT \"{client_name}\"]: No speech detected after {max_attempts} attempts, returning to wake word detection")
        play_jarvis_done_sound()
        return
    
    uri = f"ws://localhost:{port}"
    async with websockets.connect(uri, ping_interval=None, ping_timeout=None) as websocket:
        await websocket.send(user_input)
        await websocket.send("__END_OF_TRANSMISSION__")
        status = await wait_for_done_or_timeout(websocket, client_name)
        
        # Check if conversation was terminated
        if status == "terminated":
            print("[CONVERSE] Conversation terminated by user command.")
            play_jarvis_done_sound()
            return

        # waiting for audio via listen_for_follow_up, which will ping receive when hearing audio
        while True:
            user_input = await stt.receive()
            if not user_input:
                print("[CONVERSE] No more input. Ending conversation.")
                play_jarvis_done_sound()
                break

            print(f"[CONVERSE] received and sending: {user_input}")
            await websocket.send(user_input)
            await websocket.send("__END_OF_TRANSMISSION__")
            status = await wait_for_done_or_timeout(websocket, client_name)
            
            # Check if conversation was terminated
            if status == "terminated":
                print("[CONVERSE] Conversation terminated by user command.")
                play_jarvis_done_sound()
                break

# where the magic happens
async def main():
    # establish all the args passed
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--client-name", type=str, required=True)
    parser.add_argument("--card-name", type=str, required=True)
    args = parser.parse_args()

    port = args.port
    client_name = args.client_name
    card_name = args.card_name

    # ensure the bluetooth device is ready to listen, not just play
    try:
        subprocess.run(
            ["pactl", "set-card-profile", f"bluez_card.{card_name}", "headset-head-unit-msbc"],
            check=True
        )
    except subprocess.CalledProcessError as e:
        print(f"Failed to switch profile: {e}")
        raise ConnectionAbortedError("Failed to switch Bluetooth device to headset mode (might be disconnected).")


    # establish auditory things
    stt = STT(device_index=0, model_size="base.en")  # Adjust device index if needed
    tts = TTS()
    listener = Listener(mac_address=card_name, on_detect_function=lambda: wait_for_and_send_input(port, client_name, stt, tts))
    stt.device_index = listener.device_index

    # game loop:
    try:
        await listener.listen()
    finally:
        listener.cleanup()

if __name__ == "__main__":
    asyncio.run(main())