from transformers import utils
import logging
import asyncio
import websockets
import json
import argparse
from datetime import datetime

from classes.ModelsClass import ConversationalModel
from classes.ListenerClass import Listener
from classes.STTClass import STT

from skills.CalendarSkill import Calendar
from skills.WeatherSkill import Weather

# logging
logging.getLogger("accelerate").setLevel(logging.WARNING)
logging.getLogger("transformers").setLevel(logging.WARNING)
logging.getLogger("ENV").setLevel(logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)
utils.logging.set_verbosity_error()

# globals (i know but it's easy)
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

async def wait_for_done_or_timeout(websocket, timeout_seconds=300):
    # create two tasks: one that waits for wait_for_done, the other that wait's for a timeout
    # see which one finishes first
    done_task = asyncio.create_task(wait_for_done(websocket))
    timeout_task = asyncio.create_task(asyncio.sleep(timeout_seconds))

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

async def wait_for_and_send_heard_input(stt):
    uri = f"ws://localhost:{port}"
    async with websockets.connect(uri, ping_interval=None, ping_timeout=None) as websocket:
        user_input = await stt.receive()
        await websocket.send(user_input)
        await websocket.send("__END_OF_TRANSMISSION__")
        await wait_for_done_or_timeout(websocket)

        # waiting for audio via listen_for_follow_up, which will ping receive when hearing audio
        while True:
            user_input = await stt.receive()
            if not user_input:
                print("[CONVERSE] No more input. Ending conversation.")
                break
            await websocket.send(user_input)
            await websocket.send("__END_OF_TRANSMISSION__")
            await wait_for_done_or_timeout(websocket)

async def send_manual_input_with_mandatory_followup(stt, user_input):
    uri = f"ws://localhost:{port}"
    async with websockets.connect(uri, ping_interval=None, ping_timeout=None) as websocket:
        await websocket.send(user_input)
        await websocket.send("__END_OF_TRANSMISSION__")
        await wait_for_done_or_timeout(websocket)

        # waiting for audio via listen_for_follow_up, which will ping receive when hearing audio
        user_input = await stt.receive()
        if not user_input:
            print("[CONVERSE] No more input. Ending conversation.")
            return False

        else:
            print("wooooooooooooooooooo")
        
        await websocket.send(user_input + " and do NOT ask a follow up clarification or question or anything.")
        await websocket.send("__END_OF_TRANSMISSION__")
        await wait_for_done_or_timeout(websocket)
        return True

async def send_manual_input_with_followup(stt, user_input):
    uri = f"ws://localhost:{port}"
    async with websockets.connect(uri, ping_interval=None, ping_timeout=None) as websocket:
        await websocket.send(user_input)
        await websocket.send("__END_OF_TRANSMISSION__")
        await wait_for_done_or_timeout(websocket)

        # waiting for audio via listen_for_follow_up, which will ping receive when hearing audio
        while True:
            user_input = await stt.receive()
            if not user_input:
                print("No input received. Returning false")
                break
            await websocket.send(user_input)
            await websocket.send("__END_OF_TRANSMISSION__")
            await wait_for_done_or_timeout(websocket)

async def send_manual_input(user_input):
    uri = f"ws://localhost:{port}"
    async with websockets.connect(uri, ping_interval=None, ping_timeout=None) as websocket:
        await websocket.send(user_input)
        await websocket.send("__END_OF_TRANSMISSION__")
        await wait_for_done_or_timeout(websocket)

async def run_wakeup_sequence(stt, wakeup_prompt):
    prompts = [
        "Insist that I get up and start the day.",
        "Be more firm — I'm clearly not up yet.",
        "Get mildly annoyed. Make it obvious I should be awake.",
        "Act like you're done being polite. I'm pushing it.",
        "Full sarcasm. I'm obviously still in bed and ignoring you.",
        "You're mad at me now Ensure I get out of bed, and make sure there's consequences if i don't."
    ]

    initial_val = await send_manual_input_with_mandatory_followup(stt, wakeup_prompt)
    attempt = 0

    while initial_val is False:
        prompt = prompts[min(attempt, len(prompts) - 1)]
        initial_val = await send_manual_input_with_mandatory_followup(stt, prompt)
        attempt += 1

# where the magic happens
async def main():
    # establish auditory things
    stt = STT(device_index=0, model_size="base")  # Adjust device index if needed
    listener = Listener(pid=pid, vid=vid, on_detect_function=lambda: wait_for_and_send_heard_input(stt))
    stt.device_index = listener.device_index
    listener.cleanup() # end the listener's stream, since its currently hijacking the input

    # establish skills
    cal = Calendar()
    weather = Weather()

    # # game loop:
    # try:
    #     await listener.listen()
    # finally:
    #     listener.cleanup()
    # build_calendar_input_n_days(14)

    today_str = datetime.now().strftime("%A, %B %d")
    wakeup_prompt_location = "artifacts/wake_up_prompt.txt"
    wakeup_prompt = ''.join(open(wakeup_prompt_location).readlines()).replace("__TODAY__", today_str)
    if not wakeup_prompt or len(wakeup_prompt) == 0:
        raise ValueError(f"{wakeup_prompt_location} not found or malformatted")

    await run_wakeup_sequence(stt, wakeup_prompt)
    await send_manual_input("Let me know you're reviewing my schedule and checking the weather, and that you'll be back with a rundown.")
    
    weather_input = weather.build_weather_input_today(client_name=client_name)
    calendar_input = cal.build_calendar_input_n_days(1, client_name=client_name)
    await send_manual_input_with_followup(stt, weather_input + "\n\n" + calendar_input + "\n\n ensure you talk about both the weather and schedule in your response.")


if __name__ == "__main__":
    asyncio.run(main())