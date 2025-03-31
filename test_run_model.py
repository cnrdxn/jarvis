from transformers import AutoModelForCausalLM, AutoTokenizer
from transformers.utils import logging
from transformers import TextStreamer
# from ModelParams import *
logging.set_verbosity_error()

class ModelParams:
    model_path = "models/Mistral-7B-Instruct-v0.3-GPTQ-4bit"
    jarvis_prompt = "[INST] You are Jarvis, a sophisticated AI assistant with a calm, confident personality and a slight hint of sarcasm. You are articulate, efficient, and precise in your responses. If appropriate, you refer to the user as \"Sir\" and aim to be both helpful and subtly witty. Always maintain a composed tone, even when delivering critique or encountering odd tasks. Keep replies concise unless elaboration is required. Begin responding to this prompt as if you're actively assisting your user in real-time. [/INST] "

    jarvis_config = GenerationConfig(
        temperature=0.7,
        top_p=0.9,
        top_k=40,
        repetition_penalty=1.15,
        do_sample=True,
        max_new_tokens=200,
    )

tokenizer = AutoTokenizer.from_pretrained(ModelParams.model_path, use_fast=True)
model = AutoModelForCausalLM.from_pretrained(
    ModelParams.model_path,
    device_map="auto",
    trust_remote_code=True
)

prompt = ModelParams.jarvis_prompt + "explain potential energy to me"
inputs = tokenizer(prompt, return_tensors="pt").to('cuda')

# print out one by one
streamer = TextStreamer(tokenizer, skip_prompt = True, skip_special_tokens = True)
bleh = model.generate(
    **inputs,
    max_new_tokens = 1000,
    streamer = streamer
)