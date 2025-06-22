# OpenAI Function Calling Integration Tech Spec

## Overview

This technical specification outlines the implementation plan for integrating OpenAI's Function Calling feature with Jarvis to enable skill activation through natural language requests. The goal is to allow Jarvis to intelligently detect user requests, execute appropriate skills, and provide meaningful feedback about the results.

## Current Architecture Analysis

### Existing Flow
1. **Speech-to-Text** (`listener_client.py`): Captures speech and sends text via WebSocket
2. **Brain** (`brain.py`): Receives text, forwards to ConversationalModel
3. **LLM** (`ModelsClassOpenAI.py`): Processes text, streams response with TTS
4. **Skills** (`skills/`): Standardized classes with `execute()` methods

### Current Pain Points
- No mechanism to detect when requests should trigger skills
- `parse_output()` method exists but is not implemented
- Skills are available but not integrated into conversation flow
- No way to handle request acknowledgment → execution → result reporting

## Proposed Architecture

### 1. Two-Model Integration within ConversationalModel

Integrate a `FunctionDispatchModel` **within** the existing `ConversationalModel` class, preserving the current streaming response capabilities:

```python
class ConversationalModel:
    def __init__(self):
        # ... existing code unchanged ...
        self.function_dispatch = FunctionDispatchModel()
    
    def ask(self, text, speak=True):
        self.addToQueue(text)  # Add user input to conversation
        
        # Step 1: Check for functions using full conversation context
        has_functions, function_results = self.function_dispatch.detect_and_execute(self.current_prompt)
        
        if has_functions:
            # Step 2a: Immediate acknowledgment (preserves quick response)
            acknowledgment = "I'm on it, sir."
            self.tts_client.play_specified_audio(acknowledgment)
            self.tts_client.wait_until_done()
            
            # Step 2b: Add function results to conversation (internal communication)
            self._add_function_results_to_conversation(function_results)
        
        # Step 3: Normal streaming response (unchanged existing logic!)
        self._execute_streaming_response()

class FunctionDispatchModel:
    def __init__(self):
        self.openai_client = openai.OpenAI(api_key=Config().get_key("API_KEYS", "openapi"))
        self.model = "gpt-4o-mini"
        self.skills_registry = SkillsRegistry()
    
    def detect_and_execute(self, conversation_history):
        # Uses full conversation for context, returns results
        # Does NOT modify conversation - only reads from it
        pass
```

### 2. Enhanced Conversation Flow (Preserving Streaming)

The enhanced flow maintains existing streaming capabilities while adding function detection:

```
User Input → Function Detection → [Optional: Acknowledgment + Execution] → Streaming Response
    ↓              ↓                            ↓                              ↓
STT Input → FunctionDispatchModel → [Function Results added to context] → ConversationalModel (UNCHANGED)
```

**Key Design Principles:**
- **Streaming Preserved**: Existing streaming response logic remains completely unchanged
- **Context Sharing**: Both models read from same conversation history (`self.current_prompt`)  
- **One-Way Communication**: FunctionDispatchModel only reads; ConversationalModel manages conversation state
- **Quick Response**: Immediate acknowledgment maintains Jarvis's responsiveness

### 3. Skill Registration System

Automatically discover and register all skills with their available methods:

```python
def _initialize_skills(self):
    skills = {}
    # Auto-discover all skill classes
    for skill_name in ['GoveeSkill', 'CalendarSkill', 'WeatherSkill']:
        skill_class = getattr(__import__(f'skills.{skill_name}'), skill_name)
        skills[skill_name] = skill_class()
    return skills
```

## Implementation Details

### Phase 1: Function Tools Generation

**File: `classes/SkillsRegistry.py` (New)**

Create a dynamic skill registration system that introspects available skill methods and generates OpenAI function schemas:

```python
class SkillsRegistry:
    def __init__(self):
        self.skills = self._load_skills()
        self.function_tools = self._generate_function_tools()
    
    def _load_skills(self):
        """Dynamically import and instantiate all skill classes"""
        
    def _generate_function_tools(self):
        """Generate OpenAI function schemas from skill methods"""
        
    def _extract_method_signature(self, method):
        """Use introspection to extract method parameters and types"""
        
    def execute_function(self, function_name, arguments):
        """Route function calls to appropriate skill methods"""
```

**Available Functions to Register:**

Based on analysis of existing skills:

1. **GoveeSkill**:
   - `get_devices(format_type: str = "developer")` → Get list of smart home devices
   - `turn_on_plug(device_name: str)` → Turn on smart plug
   - `turn_off_plug(device_name: str)` → Turn off smart plug  
   - `turn_on_led_strip(device_name: str)` → Turn on LED strip
   - `turn_off_led_strip(device_name: str)` → Turn off LED strip

2. **CalendarSkill**:
   - `get_events_for_n_days(num_days: int)` → Get calendar events
   - `build_calendar_input_n_days(num_days: int, client_name: str)` → Get formatted calendar summary

3. **WeatherSkill**:
   - `build_weather_input_today(client_name: str)` → Get today's weather summary

### Phase 2: Function Dispatch Model Integration

**File: `classes/ModelsClassOpenAI.py` (Modify)**

Integrate `FunctionDispatchModel` within `ConversationalModel` while preserving streaming:

```python
class ConversationalModel:
    def __init__(self):
        # ... existing initialization unchanged ...
        self.function_dispatch = FunctionDispatchModel()
    
    def ask(self, text, speak=True):
        self.addToQueue(text)  # Add user input to conversation
        
        # Step 1: Check for functions using FULL conversation context
        has_functions, function_results = self.function_dispatch.detect_and_execute(self.current_prompt)
        
        if has_functions:
            # Step 2a: Immediate acknowledgment (preserves quick response)
            acknowledgment = "I'm on it, sir."
            print(f"[JARVIS OUTPUT]: {acknowledgment}")
            self.tts_client.play_specified_audio(acknowledgment)
            self.tts_client.wait_until_done()
            
            # Step 2b: Add function results to conversation (internal communication)
            self._add_function_results_to_conversation(function_results)
        
        # Step 3: Execute existing streaming response logic (UNCHANGED)
        self._execute_existing_streaming_response()
    
    def _add_function_results_to_conversation(self, function_results):
        """Add function execution results to conversation with special role"""
        results_summary = "Function execution results:\n"
        
        for result in function_results:
            if result["result"]["success"]:
                results_summary += f"✓ {result['function']}: {result['result'].get('message', 'Success')}\n"
                if 'result' in result["result"]:
                    results_summary += f"  Data: {result['result']['result']}\n"
            else:
                results_summary += f"✗ {result['function']}: {result['result'].get('error', 'Failed')}\n"
        
        # Add to conversation with special role so Jarvis knows this is function feedback
        self.current_prompt.append({
            "role": "system",  # System role indicates this is internal function feedback
            "content": f"[INTERNAL FUNCTION RESULTS] {results_summary}Please provide a natural response about these results to the user."
        })
    
    def _execute_existing_streaming_response(self):
        """Execute the existing streaming response logic unchanged"""
        # This is your current streaming implementation from lines 100-137
        # NO CHANGES to existing streaming/TTS logic
        print("[JARVIS OUTPUT]: ", end='')
        stream = self.openai_client.chat.completions.create(
            model=self.model,
            messages=self.current_prompt,  # Now includes function results if any
            stream=True
        )
        # ... rest of existing streaming logic unchanged ...

class FunctionDispatchModel:
    def __init__(self):
        self.openai_client = openai.OpenAI(api_key=Config().get_key("API_KEYS", "openapi"))
        self.model = "gpt-4o-mini"
        self.skills_registry = SkillsRegistry()
        
    def detect_and_execute(self, conversation_history):
        """
        Detect if conversation requires function calls and execute them
        READS from conversation history but does NOT modify it
        Returns: (has_functions, function_results)
        """
        try:
            # Step 1: Use FULL conversation context for function detection
            response = self.openai_client.chat.completions.create(
                model=self.model,
                messages=conversation_history,  # Full context enables "turn them off" etc.
                tools=self.skills_registry.function_tools,
                tool_choice="auto"
            )
            
            # Step 2: Check if functions were called
            if response.choices[0].message.tool_calls:
                return True, self._execute_function_calls(response.choices[0].message.tool_calls)
            else:
                # No functions called - this is conversational
                return False, None
                
        except Exception as e:
            logging.error(f"Function detection error: {e}")
            return False, None
    
    def _execute_function_calls(self, tool_calls):
        """Execute function calls and return structured results"""
        results = []
        
        for tool_call in tool_calls:
            function_name = tool_call.function.name
            arguments = json.loads(tool_call.function.arguments)
            
            # Execute the function
            result = self.skills_registry.execute_function(function_name, arguments)
            results.append({
                "function": function_name,
                "arguments": arguments,
                "result": result
            })
        
        return results
```

### Phase 3: Enhanced Brain Logic

**File: `ecosystem/brain.py` (NO CHANGES REQUIRED)**

Since function calling is now integrated within `ConversationalModel`, **no changes are needed** to `brain.py`. The existing conversation flow remains completely unchanged:

```python
# Existing brain.py continues to work exactly as before
async def converse(user_input, websocket):
    memory_clear_event.set()  # reset timer
    conversational_model.ask(user_input)  # Now internally handles function calling
    await websocket.send('{"status": "complete"}')
```

**Key Benefits:**
- **Zero changes to brain.py**: Existing websocket handling preserved
- **Streaming maintained**: All streaming/TTS logic unchanged  
- **Context preserved**: Function detection uses full conversation history
- **Clean separation**: Function logic contained within ConversationalModel

### Phase 4: Error Handling & Edge Cases

**Robust Error Handling:**

1. **OpenAI API Failures**: Graceful fallback to conversational mode
2. **Skill Execution Failures**: Report specific errors to user
3. **Invalid Function Arguments**: Handle gracefully with user feedback
4. **Rate Limiting**: Implement backoff and user notification
5. **Network Issues**: Timeout handling and retry logic

**Edge Cases:**

1. **Ambiguous Requests**: "Turn on the lights" when multiple light devices exist
2. **Mixed Requests**: "Turn on the lights and tell me about tomorrow's weather"
3. **Invalid Device Names**: Graceful handling with suggestions
4. **Skill Unavailability**: Handle when skills are offline or unavailable

## Flow Diagrams

### Successful Function Call Flow (Preserving Streaming)
```
User: "Turn on the living room lights"
  ↓
Speech-to-Text: "Turn on the living room lights"
  ↓
ConversationalModel.ask(): addToQueue(user_input)
  ↓
FunctionDispatchModel.detect_and_execute(full_conversation_context)
  ↓
OpenAI Function Calling: Returns turn_on_led_strip("living room lights")
  ↓
Skills Registry: Executes GoveeSkill.turn_on_led_strip()
  ↓
Immediate Acknowledgment: "I'm on it, sir." (TTS plays instantly)
  ↓
Function Results added to conversation with [INTERNAL FUNCTION RESULTS]
  ↓
Existing Streaming Response: "The living room lights are now on, sir." (streamed)
```

### Conversational Flow (No Functions - UNCHANGED)
```
User: "How are you feeling today?"
  ↓
Speech-to-Text: "How are you feeling today?"
  ↓
ConversationalModel.ask(): addToQueue(user_input)
  ↓
FunctionDispatchModel.detect_and_execute(): No functions detected
  ↓
Existing Streaming Response: "I'm functioning optimally, sir. How may I assist you today?"
  (Normal streaming flow completely unchanged)
```

### Contextual Request Flow (Key Benefit)
```
User: "Turn on the living room lights"
Jarvis: "The living room lights are now on, sir."
User: "Now make them brighter"  ← Contextual reference
  ↓
ConversationalModel.ask(): addToQueue("Now make them brighter")
  ↓
FunctionDispatchModel: Receives FULL conversation history
  ↓
OpenAI Function Calling: Understands "them" = "living room lights"
  ↓
Skills Registry: Executes adjust_brightness("living room lights", "brighter")
  ↓
Streaming Response: "I've increased the brightness of the living room lights, sir."
```

### Error Handling Flow
```
User: "Turn on the bedroom lights"
  ↓
Function Dispatch: Detects turn_on_led_strip("bedroom lights")
  ↓
Acknowledgment: "I'm on it, sir."
  ↓
Skill Execution: Device not found error
  ↓
Conversational Model: "I couldn't find a device called 'bedroom lights', sir. Available devices include: living room lights, desk lamp."
```

## Benefits

1. **Natural Integration**: Users can make requests in natural language
2. **Immediate Feedback**: Acknowledgment before skill execution
3. **Error Resilience**: Graceful handling of failures
4. **Extensibility**: Easy to add new skills without modifying core logic
5. **Backwards Compatibility**: Existing conversational functionality remains unchanged
6. **Separation of Concerns**: Function calling logic is isolated and testable

## Potential Issues & Mitigations

**Issue 1: OpenAI API Latency**
- *Mitigation*: Implement acknowledgment before function execution, use async execution where possible

**Issue 2: Skill Execution Time**
- *Mitigation*: Implement timeouts, provide progress updates for long-running operations

**Issue 3: False Positives in Function Detection**
- *Mitigation*: Careful prompt engineering, fallback to conversational mode on errors

**Issue 4: Context Loss in Multi-turn Conversations**
- *Mitigation*: Maintain conversation history in ConversationalModel, pass relevant context

**Issue 5: Complex Multi-step Requests**
- *Mitigation*: Start with simple single-function calls, evolve to handle complex workflows