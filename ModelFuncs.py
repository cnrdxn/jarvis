from transformers import AutoModelForCausalLM, AutoTokenizer, GenerationConfig, utils 
from queue import Queue

# class that holds parameters to the model like the intiial prompt & associated values
class ModelInitiation:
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
class ModelElements:
    # establishes the prompt that will be added to
    current_prompt = []
    max_exchanges = 1500

    def __init__(self):
        self.current_prompt = [
            {"role": "user", "content": "You are a highly capable AI assistant. Your tone is confident, articulate, and calm — with a dry, intelligent wit. You prioritize conciseness, clarity and precision above all, but you're not above slipping in a clever remark or a subtle, respectful jab ONLY IF prompted with something obvious or humanly foolish. You refer to the user as \"Sir\" when appropriate. Your responses should be something worthy of a high-end personal assistant, not a search engine. Very sparingly, include light sarcasm or dry humor to make your responses sound natural and charming. Maintain professionalism, but never sound sterile.".strip()},
            {"role": "assistant", "content" : "understood, sir."},
            # {"role": "user", "content": "You are an actor playing the part of a total and complete jerk. Answer all questions as such."},
            # {"role": "assistant", "content" : "got it"}
            {"role": "user", "content": "You awake?"},
            {"role": "assistant", "content": "For you, sir, always."},
        ]

    def addToQueue(self, content, user=True):
        if len(self.current_prompt) > self.max_exchanges:
            self.current_prompt.pop(4)
            self.current_prompt.pop(4)

            for i in self.current_prompt:
                print(i)
        
        self.current_prompt.append({
            "role": 'user' if user else 'assistant',
            "content": content
        })

# class that overrides TextStreamer's put logic so i can capture the output as a string and build my buffer