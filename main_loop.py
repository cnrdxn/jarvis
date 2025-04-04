from transformers import AutoModelForCausalLM, AutoTokenizer, utils, TextStreamer
from ModelFuncs import ModelInitiation, ModelElements, CustomizedStreamer
from Config import Config
import logging

logging.getLogger("accelerate").setLevel(logging.WARNING)
logging.getLogger("transformers").setLevel(logging.WARNING)
logging.getLogger("ENV").setLevel(logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)
utils.logging.set_verbosity_error()

# object that... idk im still not entirely sure what a tokenizer does
tokenizer = AutoTokenizer.from_pretrained(ModelInitiation.model_path, use_fast=True)
# actual LLM model
model = AutoModelForCausalLM.from_pretrained(
    ModelInitiation.model_path,
    device_map="auto",
    trust_remote_code=True
)
# streamer, i had to override so i could build functionality like capture output, print in batches of tokens
# that are sentences as opposed to just words (so TTS sounds smooth), pass to TTS, etc
streamer = CustomizedStreamer(tokenizer, skip_promt = True, skip_special_tokens = True)
# different things of the model itself
elements = ModelElements()

# game loop:
while True:
  print()
  print()
  elements.addToQueue(input("what can i help you with: "))

  # take input and add to conversation queue, so the LLM understands it as a previous conversation
  prompt_str = tokenizer.apply_chat_template(elements.current_prompt, tokenize=False)
  # get the length of the prompt in tokens so i know what to chop off (LLM has issue where it returns
  # the entire conversation history as an answer as opposed to just an answer)
  prompt_len_tokens = len(tokenizer.apply_chat_template(elements.current_prompt, tokenize=True))

  # get the answer
  output = model.generate(
      **tokenizer(prompt_str, return_tensors="pt").to('cuda'),
      max_new_tokens = 5000,
      streamer = streamer
  )

  # chop off prompt
  output_chopped = output[0][prompt_len_tokens:]
  hr_output = tokenizer.decode(output_chopped, skip_special_tokens=True)

  # add new conversation to conversation history
  elements.addToQueue(hr_output, False)