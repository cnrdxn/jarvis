from transformers import AutoModelForCausalLM, AutoTokenizer, GenerationConfig, utils 
from transformers import TextStreamer
from params import ModelParams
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

prompt = ModelParams.jarvis_prompt + "how has your day been?"
# prompt = "explain potential energy to me"
inputs = tokenizer(prompt, return_tensors="pt").to('cuda')

# print out one by one
streamer = TextStreamer(tokenizer, skip_prompt = True, skip_special_tokens = True)
bleh = model.generate(
    **inputs,
    max_new_tokens = 1000,
    streamer = streamer
)

print(type(bleh))