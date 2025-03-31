from transformers import AutoModelForCausalLM, AutoTokenizer, GenerationConfig, utils 

# class that holds parameters to the model like the intiial prompt & associated values
class ModelParams:
    model_path = "models/Mistral-7B-Instruct-v0.3-GPTQ-4bit"
    jarvis_prompt = "You are a highly capable AI assistant. Your tone is confident, articulate, and calm — with a dry, intelligent wit. You prioritize clarity and precision, but you're not above slipping in a clever remark or a subtle, respectful jab ONLY IF prompted with something obvious or humanly foolish. You refer to the user as \"Sir\" when appropriate. Your answers should be concise, helpful, and smoothly spoken — like something worthy of a high-end personal assistant, not a search engine. Very sparingly, include light sarcasm or dry humor to make your responses sound natural and charming. Maintain professionalism, but never sound sterile."

    jarvis_config = GenerationConfig(
        temperature=0.7,
        top_p=0.9,
        top_k=40,
        repetition_penalty=1.15,
        do_sample=True,
        max_new_tokens=200,
    )

# class that overrides TextStreamer's put logic so i can capture the output as a string and build my buffer