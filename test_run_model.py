from transformers import AutoModelForCausalLM, AutoTokenizer, utils, TextStreamer
from ModelFuncs import ModelInitiation, ModelElements, CustomizedStreamer
from Config import Config
import logging

logging.getLogger("accelerate").setLevel(logging.WARNING)
logging.getLogger("transformers").setLevel(logging.WARNING)
logging.getLogger("ENV").setLevel(logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)
utils.logging.set_verbosity_error()

config = Config()
TTS_key = config.get_key("API_KEYS", "eleven_labs_tts")

# object that... idk im still not entirely sure what a tokenizer does
tokenizer = AutoTokenizer.from_pretrained(ModelInitiation.model_path, use_fast=True)
model = AutoModelForCausalLM.from_pretrained(
    ModelInitiation.model_path,
    device_map="auto",
    trust_remote_code=True
)
streamer = CustomizedStreamer(tokenizer, skip_promt = True, skip_special_tokens = True)

elements = ModelElements()

'''
thoughts:
- things that need to happen:
  - user input 
  - build master input (LIST OF TENSORS, TEXT AND LENGTH)
  - 
  - adding tuple of prompt and tokens to the master queue
  - respond
  - if prompt is too big, pop first addition
- each element of queue will be a call and response
- order:
  1. input
  2. build master input (LIST OF TENSORS, AND LENGTH)
  3. respond
  4. compile call and response into element of queue
  - 
'''

# while True:


while True:
  print()

  #################################################################################
  ##################### This is the window where time matters #####################

  print()
  elements.addToQueue(input("what can i help you with: "))
  print()

  prompt_str = tokenizer.apply_chat_template(elements.current_prompt, tokenize=False)
  prompt_len_tokens = len(tokenizer.apply_chat_template(elements.current_prompt, tokenize=True))

  output = model.generate(
      **tokenizer(prompt_str, return_tensors="pt").to('cuda'),
      max_new_tokens = 1000,
      streamer = streamer
  )

  output_chopped = output[0][prompt_len_tokens:]
  hr_output = tokenizer.decode(output_chopped, skip_special_tokens=True)

  # print(hr_output)
  #################################################################################
  #################################################################################
  
  elements.addToQueue(hr_output, False)