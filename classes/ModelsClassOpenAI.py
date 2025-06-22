from classes.Config import Config
from classes.TTSClass import TTS
from classes.MemoryClass import Memory
from classes.SkillsRegistry import SkillsRegistry
# from classes.HandlerClass import Handler
import asyncio
import openai
import json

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

######################### Function Dispatch Model #########################
class FunctionDispatchModel:
    def __init__(self):
        self.openai_client = openai.OpenAI(api_key=Config().get_key("API_KEYS", "openapi"))
        self.model = "gpt-4o-mini"
        self.skills_registry = SkillsRegistry()
        
    def detect_and_execute(self, conversation_history):
        """
        Detect if conversation requires function calls and execute them
        READS from conversation history but does NOT modify it
        Returns: (has_functions, function_results)
        """
        try:
            # Step 1: Use FULL conversation context for function detection
            response = self.openai_client.chat.completions.create(
                model=self.model,
                messages=conversation_history,  # Full context enables "turn them off" etc.
                tools=self.skills_registry.function_tools,
                tool_choice="auto"
            )
            
            # Step 2: Check if functions were called
            if response.choices[0].message.tool_calls:
                return True, self._execute_function_calls(response.choices[0].message.tool_calls)
            else:
                # No functions called - this is conversational
                return False, None
                
        except Exception as e:
            logging.error(f"Function detection error: {e}")
            return False, None
    
    def _execute_function_calls(self, tool_calls):
        """Execute function calls and return structured results"""
        results = []
        
        for tool_call in tool_calls:
            function_name = tool_call.function.name
            arguments = json.loads(tool_call.function.arguments)
            
            # Execute the function
            result = self.skills_registry.execute_function(function_name, arguments)
            results.append({
                "function": function_name,
                "arguments": arguments,
                "result": result
            })
        
        return results

######################### Conversational Model #########################
class ConversationalModel:
    # where the model lives

    def __init__(self):
        self.tts_client = TTS()
        self.memory = Memory()
        # self.handler = Handler()
        self.loop = asyncio.get_event_loop()
        self.function_dispatch = FunctionDispatchModel()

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
        self.addToQueue(text)  # Add user input to conversation
        
        # Step 1: Check for functions using FULL conversation context
        has_functions, function_results = self.function_dispatch.detect_and_execute(self.current_prompt)
        
        if has_functions:
            # Step 2a: Immediate acknowledgment (preserves quick response)
            acknowledgment = "I'm on it, sir."
            print(f"[JARVIS OUTPUT]: {acknowledgment}")
            self.tts_client.play_specified_audio(acknowledgment)
            self.tts_client.wait_until_done()
            
            # Step 2b: Add function results to conversation (internal communication)
            self._add_function_results_to_conversation(function_results)
        
        # Step 3: Execute existing streaming response logic (UNCHANGED)
        self._execute_existing_streaming_response()
    
    def _add_function_results_to_conversation(self, function_results):
        """Add function execution results to conversation with special role"""
        results_summary = "Function execution results:\n"
        
        for result in function_results:
            if result["result"]["success"]:
                results_summary += f"✓ {result['function']}: {result['result'].get('message', 'Success')}\n"
                if 'result' in result["result"]:
                    results_summary += f"  Data: {result['result']['result']}\n"
            else:
                results_summary += f"✗ {result['function']}: {result['result'].get('error', 'Failed')}\n"
        
        # Add to conversation with special role so Jarvis knows this is function feedback
        self.current_prompt.append({
            "role": "system",  # System role indicates this is internal function feedback
            "content": f"[INTERNAL FUNCTION RESULTS] {results_summary}Please provide a natural response about these results to the user."
        })
    
    def _execute_existing_streaming_response(self):
        """Execute the existing streaming response logic unchanged"""
        print("[JARVIS OUTPUT]: ", end='')
        # Call GPT-4o with streaming
        stream = self.openai_client.chat.completions.create(
            model=self.model,
            messages=self.current_prompt,  # Now includes function results if any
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