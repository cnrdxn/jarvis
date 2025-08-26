from classes.Config import Config
from classes.TTSClass import TTS
from classes.MemoryClass import Memory
from classes.SkillsRegistry import SkillsRegistry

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
        
    def detect_functions(self, conversation_history):
        """
        Detect if conversation requires function calls (FAST - detection only)
        Returns: (has_functions, tool_calls)
        """
        try:
            response = self.openai_client.chat.completions.create(
                model=self.model,
                messages=conversation_history,
                tools=self.skills_registry.function_tools,
                tool_choice="auto"
            )
            
            if response.choices[0].message.tool_calls:
                return True, response.choices[0].message.tool_calls
            else:
                return False, None
                
        except Exception as e:
            logging.error(f"Function detection error: {e}")
            return False, None
    
    def execute_functions(self, tool_calls):
        """
        Execute function calls (SLOW - separate from detection)
        Returns: function_results
        """
        return self._execute_function_calls(tool_calls)
    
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

    def __init__(self, visual_sync_callback=None):
        self.tts_client = TTS(visual_sync_callback=visual_sync_callback)
        self.memory = Memory()
        self.loop = asyncio.get_event_loop()
        self.function_dispatch = FunctionDispatchModel()

        self.model = "gpt-4o-mini"

        self.openai_client = openai.OpenAI(api_key=Config().get_key("API_KEYS", "openapi"))
        # how long we talk for
        self.max_exchanges = 1500

        # load activation keywords for function calling optimization
        self.activation_keywords = self._load_activation_keywords()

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
        self.ask("I'm testing your voice. Repeat EXACTLY after me, and understand this is purely for testing purposes: \"Hello, sir.\"", client_type="audio")

    def _load_activation_keywords(self):
        """Load activation keywords from artifacts/activation_keys.txt"""
        try:
            with open("artifacts/activation_keys.txt", "r") as f:
                keywords = [line.strip().lower() for line in f.readlines() if line.strip()]
            return keywords
        except FileNotFoundError:
            logging.warning("activation_keys.txt not found, function calling will always run")
            return []
        except Exception as e:
            logging.error(f"Error loading activation keywords: {e}")
            return []

    def _contains_activation_keywords(self, text):
        """Check if text contains any activation keywords"""
        if not self.activation_keywords:
            return True  # If no keywords loaded, always allow function calling
        
        text_lower = text.lower()
        return any(keyword in text_lower for keyword in self.activation_keywords)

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

    # THIS CANNOT BE AWAITED
    def ask(self, text, speak=True, client_type="audio"):
        self.addToQueue(text)  # Add user input to conversation
        
        # Step 1: Check for activation keywords before function detection
        has_functions = False
        tool_calls = None
        
        if self._contains_activation_keywords(text):
            # Only run function detection if activation keywords are present
            has_functions, tool_calls = self.function_dispatch.detect_functions(self.current_prompt)
        
        if has_functions:
            # Step 2: IMMEDIATE acknowledgment (no waiting!)
            acknowledgment = "I'm on it, sir."
            print(f"[JARVIS OUTPUT]: {acknowledgment}")
            if speak and client_type == "audio":
                self.tts_client.play_specified_audio(acknowledgment)
                self.tts_client.wait_until_done()
            
            # Step 3: Execute functions (slow API calls happen here)
            function_results = self.function_dispatch.execute_functions(tool_calls)
            
            # Step 4: Add function results to conversation
            self._add_function_results_to_conversation(function_results)
        
        # Step 5: Execute existing streaming response logic and return response
        return self._execute_existing_streaming_response(client_type)
    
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
    
    def _execute_existing_streaming_response(self, client_type="audio"):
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
                        if client_type == "audio":
                            self.tts_client.play_specified_audio(current_speakable_chunk)
                        current_speakable_chunk = ""

        # If any leftover text after stream ends, print it
        if current_speakable_chunk:
            print(current_speakable_chunk, flush=True)
            if client_type == "audio":
                self.tts_client.play_specified_audio(current_speakable_chunk)
        print()
        
        # add new conversation to conversation history
        self.addToQueue(full_reply, False)
        if client_type == "audio":
            self.tts_client.wait_until_done()
        
        return full_reply