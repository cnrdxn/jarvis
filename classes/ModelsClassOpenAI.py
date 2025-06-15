from classes.Config import Config
from classes.TTSClass import TTS
from classes.MemoryClass import Memory
# from classes.HandlerClass import Handler
import asyncio
import openai

import logging
logging.getLogger("accelerate").setLevel(logging.WARNING)
logging.getLogger("transformers").setLevel(logging.WARNING)
logging.getLogger("ENV").setLevel(logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)

SPLIT_PUNCTUATION = [".", "!", "?", "..."]

# for debug purposes
def pretty_print_chat_history(chat_history):
    for message in chat_history:
        role = message["role"]
        content = message["content"]
        print(f'{{"role": "{role}", "content": "{content}"}}')

######################### Conversational Model #########################
class ConversationalModel:
    # where the model lives

    def __init__(self):
        self.tts_client = TTS()
        self.memory = Memory()
        # self.handler = Handler()
        self.loop = asyncio.get_event_loop()

        self.model = "gpt-4o-mini"

        self.openai_client = openai.OpenAI(api_key=Config().get_key("API_KEYS", "openapi"))
        # how long we talk for
        self.max_exchanges = 1500

        # made it a seperate file so I can edit it easily
        self.input_prompt = ''.join(open("prompts/initial_prompt_compartmentalized_with_json.txt").readlines()).replace("\n", " ")

        # establish the number of tokens per exchange we can have before deciding to wipe the queue
        self.current_prompt = [
            {"role": "user", "content": self.input_prompt.strip()},
            {"role": "assistant", "content" : "understood, sir."},
            {"role": "user", "content": "You awake?"},
            {"role": "assistant", "content": "For you, sir, always."},
            {"role": "user", "content": "Are you ready to get to work?"},
            {"role": "assistant", "content": "I have indeed been intialized, sir. I'm online and ready."},
        ]

        # since the nature of the model requires a feed of the prompt each time, this builds the prompt that can then get fed into the 
        # conversational function
        self.current_prompt_text = ""
        for i in self.current_prompt:
            self.current_prompt_text = self.current_prompt_text + i["content"] 

        # initialize text to speech
        self.ask("I'm testing your voice. Repeat EXACTLY after me, and understand this is purely for testing purposes: \"Hello, sir.\"")

    def clear_memory(self):
        self.current_prompt = [
            {"role": "user", "content": self.input_prompt.strip()},
            {"role": "assistant", "content" : "understood, sir."},
            {"role": "user", "content": "You awake?"},
            {"role": "assistant", "content": "For you, sir, always."},
            {"role": "user", "content": "Are you ready to get to work?"},
            {"role": "assistant", "content": "I have indeed been intialized, sir. I'm online and ready."},
        ]

        # since the nature of the model requires a feed of the prompt each time, this builds the prompt that can then get fed into the 
        # conversational function
        self.current_prompt_text = ""
        for i in self.current_prompt:
            self.current_prompt_text = self.current_prompt_text + i["content"] 

    def addToQueue(self, content, user=True):
        if len(self.current_prompt) > self.max_exchanges:
            self.current_prompt.pop(4)
            self.current_prompt.pop(4)

        # right here is where i'll add relevant memories

        self.current_prompt.append({
            "role": 'user' if user else 'assistant',
            "content": content
        })

        self.current_prompt_text += content

    def parse_output(self, output_str):
        # self.handler.extract_and_execute_json(output_str)
        pass

    # THIS CANNOT BE AWAITED
    def ask(self, text, speak=True):
        self.addToQueue(text)

        print("[JARVIS OUTPUT]: ", end='')
        # Call GPT-4o with streaming
        stream = self.openai_client.chat.completions.create(
            model=self.model,
            messages=self.current_prompt,
            stream=True
        )

        # establish the full output and what to send to TTS
        full_reply = "" 
        current_speakable_chunk = "" 

        # how OpenAI streams
        for chunk in stream:
            content = chunk.choices[0].delta.content
            if content:
                full_reply += content
                current_speakable_chunk += content

                # check for sentence end
                for punct in SPLIT_PUNCTUATION:
                    if current_speakable_chunk.endswith(punct):
                        print(current_speakable_chunk, end="", flush=True)
                        self.tts_client.play_specified_audio(current_speakable_chunk)
                        current_speakable_chunk = ""

        # If any leftover text after stream ends, print it
        if current_speakable_chunk:
            print(current_speakable_chunk, flush=True)
            self.tts_client.play_specified_audio(current_speakable_chunk)
        print()
        

        # add new conversation to conversation history
        self.addToQueue(full_reply, False)
        self.tts_client.wait_until_done()

        # this is going to be where we take a look at jarvis's output and determine if anything should be done
        self.parse_output(full_reply)