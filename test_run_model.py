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

prompt = f"[INST] {ModelParams.jarvis_prompt.strip()} {input("What can i help you with: ").strip()} [/INST]"

# prompt = "explain potential energy to me"
inputs = tokenizer(prompt, return_tensors="pt").to('cuda')

bleh = model.generate(
    **inputs,
    max_new_tokens = 1000,
    # streamer = streamer
)

print(tokenizer.decode(bleh[0], skip_special_tokens=True).replace(ModelParams.jarvis_prompt, ""))

messages = [
{"role": "user", "content": "bbbbbb"},
{"role": "assistant", "content" : "aaaaa"},
{"role": "user", "content" : "bbbb"},
{"role": "assistant", "content" : "aaaaa"},
{"role": "user", "content" : "bbbbb"},
{"role": "assistant", "content" : "aaaaa"}
]
prompt = tokenizer.apply_chat_template(messages, tokenize=True)
print(prompt)