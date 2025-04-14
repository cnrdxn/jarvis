from transformers import AutoModelForCausalLM, AutoTokenizer, utils
from classes.ModelsClass_Websockets import ConversationalModel, InputClassificationModel
import logging
from time import perf_counter

logging.getLogger("accelerate").setLevel(logging.WARNING)
logging.getLogger("transformers").setLevel(logging.WARNING)
logging.getLogger("ENV").setLevel(logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)
utils.logging.set_verbosity_error()

# the conversational model & its functions
conversational_model = ConversationalModel()
input_classification_model = InputClassificationModel()

# game loop:
while True:
    print()
    print()
    conversational_model.ask(input("what can i help you with: "))
    # query = input("query: ")
    # now = perf_counter()
    # print(conversational_model.query(query))
    # again = perf_counter()
    # print(again - now, "seconds")