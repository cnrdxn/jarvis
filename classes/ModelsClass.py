from transformers import AutoModelForCausalLM, AutoTokenizer, GenerationConfig, utils, TextStreamer
from classes.TTSClass import TTS
import logging
logging.getLogger("accelerate").setLevel(logging.WARNING)
logging.getLogger("transformers").setLevel(logging.WARNING)
logging.getLogger("ENV").setLevel(logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)
utils.logging.set_verbosity_error()

SPLIT_PUNCTUATION = [".", "!", "?", "..."]

######################### Conversational Model #########################
# class that holds parameters to the model like the intiial prompt & associated values
class ConversationalModelInitiation:
    # where the model lives
    model_path = "models/Mistral-7B-Instruct-v0.3-GPTQ-4bit"

    # config
    model_numeric_config = GenerationConfig(
        temperature=0.7,
        top_p=0.9,
        top_k=40,
        repetition_penalty=1.15,
        do_sample=True,
        max_new_tokens=200,
    )

# houses the current prompt
class ConversationalModel:

    def __init__(self):
        # object that... idk im still not entirely sure what a tokenizer does
        self.tokenizer = AutoTokenizer.from_pretrained(ConversationalModelInitiation.model_path, use_fast=True)
        # actual LLM model
        self.model = AutoModelForCausalLM.from_pretrained(
            ConversationalModelInitiation.model_path,
            device_map="auto",
            trust_remote_code=True
        )
        # streamer, i had to override so i could build functionality like capture output, print in batches of tokens
        # that are sentences as opposed to just words (so TTS sounds smooth), pass to TTS, etc
        self.streamer = ConversationalStreamer(self.tokenizer, skip_promt = True, skip_special_tokens = True)

        # establish the number of tokens per exchange we can have before deciding to wipe the queue
        self.max_exchanges = 1500
        self.current_prompt = [
            {"role": "user", "content": "You are a highly capable AI assistant. Your tone is confident, articulate, and calm — with a dry, intelligent wit. You prioritize conciseness, clarity and precision above all, but you're not above slipping in a clever remark or a subtle, respectful jab ONLY IF prompted with something obvious or humanly foolish. You refer to the user as \"Sir\" when appropriate. Your responses should be something worthy of a high-end personal assistant, not a search engine. Very sparingly, include light sarcasm or dry humor to make your responses sound natural and charming. Maintain professionalism, but never sound sterile.".strip()},
            {"role": "assistant", "content" : "understood, sir."},
            {"role": "user", "content": "You awake?"},
            {"role": "assistant", "content": "For you, sir, always."},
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

        self.current_prompt.append({
            "role": 'user' if user else 'assistant',
            "content": content
        })

        print("in here")
        self.current_prompt_text += content

# class that overrides TextStreamer's put logic so i can cowboy the intial prompt so it doesn't 
# freaking get printed out (amongst other things)
class ConversationalStreamer(TextStreamer):
    def __init__(self, tokenizer: "AutoTokenizer", skip_prompt: bool = False, **decode_kwargs):
        self.tokenizer = tokenizer
        self.skip_prompt = skip_prompt
        self.decode_kwargs = decode_kwargs

        # variables used in the streaming process
        self.token_cache = []
        self.print_len = 0
        self.next_tokens_are_prompt = True
        self.current_speakable_chunk = ""

        self.tts_client = TTS()

    def contains_punctuation(self, text: str):
        return any(char in SPLIT_PUNCTUATION for char in text)
    
    def put(self, value):
        """
        Receives tokens, decodes them, and prints them to stdout as soon as they form entire words.
        """
        if len(value.shape) > 1 and value.shape[0] > 1:
            raise ValueError("TextStreamer only supports batch size 1")
        elif len(value.shape) > 1:
            value = value[0]

        if self.skip_prompt and self.next_tokens_are_prompt:
            self.next_tokens_are_prompt = False
            return

        # Add the new token to the cache and decodes the entire thing.
        self.token_cache.extend(value.tolist())
        text = self.tokenizer.decode(self.token_cache, **self.decode_kwargs)

        # After the symbol for a new line, we flush the cache.
        if text.endswith("\n"):
            printable_text = text[self.print_len :]
            self.token_cache = []
            self.print_len = 0
        # If the last token is a CJK character, we print the characters.
        elif len(text) > 0 and self._is_chinese_char(ord(text[-1])):
            printable_text = text[self.print_len :]
            self.print_len += len(printable_text)
        # Otherwise, prints until the last space char (simple heuristic to avoid printing incomplete words,
        # which may change with the subsequent token -- there are probably smarter ways to do this!)
        else:
            printable_text = text[self.print_len : text.rfind(" ") + 1]
            self.print_len += len(printable_text)

        # this right here is the magical little bit of code
        if len(printable_text.strip().split()) < 4:
            # build the current cache that is what the TTS API can injest
            self.current_speakable_chunk += printable_text
            # if it seems like the current sentence has ended, print it to the screen (although later 
            # this will be send to API) and reset the sentence
            if self.contains_punctuation(printable_text):
                self.on_finalized_text(self.current_speakable_chunk)
                self.tts_client.play_specified_audio(self.current_speakable_chunk)
                self.current_speakable_chunk = ""

    def end(self):
        """Flushes any remaining cache and prints a newline to stdout."""
        # Flush the cache, if it exists
        if len(self.token_cache) > 0:
            text = self.tokenizer.decode(self.token_cache, **self.decode_kwargs)
            printable_text = text[self.print_len :]
            self.token_cache = []
            self.print_len = 0
        else:
            printable_text = ""

        self.next_tokens_are_prompt = True
        # add to the current chunk the printable text
        self.current_speakable_chunk += printable_text
        # print it (again, will be hijacked)
        self.on_finalized_text(self.current_speakable_chunk)
        self.tts_client.play_specified_audio(self.current_speakable_chunk)
        # reset it so it won't be passed later
        self.current_speakable_chunk = ""
        # wait on the tts
        self.tts_client.wait_until_done()

########################################################################

################### Input Classification Model Model ###################
# class that holds parameters to the model like the intiial prompt & associated values
class InputClassificationModelInitiation:
    # where the model lives
    model_path = "models/intent_classification"

# houses the current prompt
class InputClassificationModelElements:
    # establishes the prompt that will be added to
    current_prompt = []
    max_exchanges = 1500

    def __init__(self):
        self.current_prompt = [
            {"role": "user", "content": "You are a highly capable AI assistant. Your tone is confident, articulate, and calm — with a dry, intelligent wit. You prioritize conciseness, clarity and precision above all, but you're not above slipping in a clever remark or a subtle, respectful jab ONLY IF prompted with something obvious or humanly foolish. You refer to the user as \"Sir\" when appropriate. Your responses should be something worthy of a high-end personal assistant, not a search engine. Very sparingly, include light sarcasm or dry humor to make your responses sound natural and charming. Maintain professionalism, but never sound sterile.".strip()},
            {"role": "assistant", "content" : "understood, sir."},
            {"role": "user", "content": "You awake?"},
            {"role": "assistant", "content": "For you, sir, always."},
        ]

        self.current_prompt_text = ""
        for i in self.current_prompt:
            self.current_prompt_text = self.current_prompt_text + i["content"] 
        

    def addToQueue(self, content, user=True):
        if len(self.current_prompt) > self.max_exchanges:
            self.current_prompt.pop(4)
            self.current_prompt.pop(4)

        self.current_prompt.append({
            "role": 'user' if user else 'assistant',
            "content": content
        })

        self.current_prompt_text += content