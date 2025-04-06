from transformers import AutoModelForCausalLM, AutoTokenizer, utils
from classes.ModelsClass import ConversationalModelInitiation, ConversationalModelElements, CustomizedStreamer
import logging

logging.getLogger("accelerate").setLevel(logging.WARNING)
logging.getLogger("transformers").setLevel(logging.WARNING)
logging.getLogger("ENV").setLevel(logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)
utils.logging.set_verbosity_error()

# object that... idk im still not entirely sure what a tokenizer does
conversational_tokenizer = AutoTokenizer.from_pretrained(ConversationalModelInitiation.model_path, use_fast=True)
# actual LLM model
model = AutoModelForCausalLM.from_pretrained(
    ConversationalModelInitiation.model_path,
    device_map="auto",
    trust_remote_code=True
)
# streamer, i had to override so i could build functionality like capture output, print in batches of tokens
# that are sentences as opposed to just words (so TTS sounds smooth), pass to TTS, etc
conversational_streamer = CustomizedStreamer(conversational_tokenizer, skip_promt = True, skip_special_tokens = True)
# different things of the model itself
conversational_model_elements = ConversationalModelElements()

# game loop:
while True:
  print()
  print()
  conversational_model_elements.addToQueue(input("what can i help you with: "))

  # take input and add to conversation queue, so the LLM understands it as a previous conversation
  prompt_str = conversational_tokenizer.apply_chat_template(conversational_model_elements.current_prompt, tokenize=False)
  # get the length of the prompt in tokens so i know what to chop off (LLM has issue where it returns
  # the entire conversation history as an answer as opposed to just an answer)
  prompt_len_tokens = len(conversational_tokenizer.apply_chat_template(conversational_model_elements.current_prompt, tokenize=True))

  # get the answer
  output = model.generate(
      **conversational_tokenizer(prompt_str, return_tensors="pt").to('cuda'),
      max_new_tokens = 5000,
      streamer = conversational_streamer
  )

  # chop off prompt
  output_chopped = output[0][prompt_len_tokens:]
  hr_output = conversational_tokenizer.decode(output_chopped, skip_special_tokens=True)

  # add new conversation to conversation history
  conversational_model_elements.addToQueue(hr_output, False)