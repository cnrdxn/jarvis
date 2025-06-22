First read ModelsClassOpenAI.py and understand it top to bottom. Understand through and through what happens when `model.ask` is called. 

Then, read the documentation for OpenAI's function calling found in house-butler/techspecs/OpenAiFunctionCalling.md. REALLY understand how this system works. What happens when the model doesn't know what funciton to call? what happens when it does? Really internalize it. 

Then, create a detailed tech spec called "requests_tech_spec.md" inside `techspecs/` that outlines a plan on how to build the following:

I want to leverage OpenAI's Function Calling feature to allow Jarvis to activate skills. This will be done by creating another OpenAI model inside of ModelsClassOpenAI's class ConversationalModel that takes in every request passed to the `ask` method of Jarvis and passes it to the OpenAI's Function Calling feature. Elements needed are:
- The functions passed to OpenAI will be all the methods available in each class within `skills/`
- Should the OpenAI function call return an valid suggested function argument, the designated method will be called and, this is important, the resulting return value from the method will be passed back to Jarvis so he can inform me either "this thing worked" or "here's the next 7 days on your calendar" or whatever it may be

Things to consider:
- How should the flow go to where Jarvis receives the request, says "yes im on it" or something similar, then waits for the response from the method, then tells me the resulting information?
- ensure the new model handles invalid requests gracefully, to where if OpenAI doesn't return a suggested function and instead returns something else, it's understood that what was said was not a request and is simply conversational
- ensure the flow is robust, as awaiting can introduce complexity

Ensure your proposed archtecture will work from top to bottom. If you see a fundamental flaw in the ask, propose a change that you think will work better (obviously run it by me beforehand though). Think really hard about this, think harder.