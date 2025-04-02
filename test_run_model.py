from transformers import AutoModelForCausalLM, AutoTokenizer, utils, TextStreamer
from ModelFuncs import ModelParams
import logging

logging.getLogger("accelerate").setLevel(logging.WARNING)
logging.getLogger("transformers").setLevel(logging.WARNING)
logging.getLogger("ENV").setLevel(logging.WARNING)
utils.logging.set_verbosity_error()

tokenizer = AutoTokenizer.from_pretrained(ModelParams.model_path, use_fast=True)
model = AutoModelForCausalLM.from_pretrained(
    ModelParams.model_path,
    device_map="auto",
    trust_remote_code=True
)
streamer = TextStreamer(tokenizer, skip_promt = True, skip_special_tokens = True)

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

# prompt = f"[INST] {ModelParams.jarvis_prompt.strip()} {input("What can i help you with: ").strip()} [/INST]"

prompt = [
{"role": "user", "content": ModelParams.jarvis_prompt.strip()},
{"role": "assistant", "content" : "understood, sir. i'm here to help."},
]

while True:
  prompt.append({
    "role": "user",
    "content": input("what can i help you with: ")
  })

  prompt_str = tokenizer.apply_chat_template(prompt, tokenize=False)
  prompt_len_tokens = len(tokenizer.apply_chat_template(prompt, tokenize=True))

  output = model.generate(
      **tokenizer(prompt_str, return_tensors="pt").to('cuda'),
      max_new_tokens = 1000,
      # streamer = streamer
  )

  output_chopped = output[0][prompt_len_tokens:]
  hr_output = tokenizer.decode(output_chopped, skip_special_tokens=True)

  print(hr_output)
  prompt.append({
      "role": "assistant",
      "content": hr_output
  })