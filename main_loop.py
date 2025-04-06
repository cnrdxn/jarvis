from transformers import AutoModelForCausalLM, AutoTokenizer, utils
from classes.ModelsClass import ConversationalModelInitiation, ConversationalModel, ConversationalStreamer
import logging

logging.getLogger("accelerate").setLevel(logging.WARNING)
logging.getLogger("transformers").setLevel(logging.WARNING)
logging.getLogger("ENV").setLevel(logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)
utils.logging.set_verbosity_error()

# different things of the model itself
conversational_model = ConversationalModel()

# game loop:
while True:
  print()
  print()
  conversational_model.addToQueue(input("what can i help you with: "))

  # take input and add to conversation queue, so the LLM understands it as a previous conversation
  prompt_str = conversational_model.tokenizer.apply_chat_template(conversational_model.current_prompt, tokenize=False)
  # get the length of the prompt in tokens so i know what to chop off (LLM has issue where it returns
  # the entire conversation history as an answer as opposed to just an answer)
  prompt_len_tokens = len(conversational_model.tokenizer.apply_chat_template(conversational_model.current_prompt, tokenize=True))

  # get the answer
  output = conversational_model.model.generate(
      **conversational_model.tokenizer(prompt_str, return_tensors="pt").to('cuda'),
      max_new_tokens = 5000,
      streamer = conversational_model.streamer
  )

  # chop off prompt
  output_chopped = output[0][prompt_len_tokens:]
  hr_output = conversational_model.tokenizer.decode(output_chopped, skip_special_tokens=True)

  # add new conversation to conversation history
  conversational_model.addToQueue(hr_output, False)