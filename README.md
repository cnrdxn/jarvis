# 🤖 Jarvis Home Assistant

*"For you, sir, always."*

## Overview

This project is a Python-based virtual home assistant designed to replicate the sophisticated AI butler experience of Jarvis from the Iron Man films. Unlike simple voice assistants that respond to basic commands, this system is architected to be a true digital butler - proactive, contextually aware, and capable of complex reasoning and task execution.

**This isn't just another voice assistant.** While Alexa and Google Assistant excel at answering questions and controlling smart devices, Jarvis is designed to be your personal aide-de-camp - managing your digital life, anticipating your needs, and executing complex multi-step tasks with the sophistication you'd expect from a human assistant.

## What Makes This Different?

### 🧠 **Contextual Intelligence**
- **Conversational Memory**: Maintains context across conversations, not just single commands
- **Relationship Awareness**: Understands your preferences, routines, and personal context
- **Proactive Assistance**: Doesn't just respond - anticipates and suggests

### 🏠 **True Home Integration**
- **Personal Data Access**: Reads/writes emails, manages calendar, handles communications
- **Environmental Control**: Manages lighting, climate, and other smart home systems
- **Routine Automation**: Learns and executes your daily patterns

### 🎯 **Sophisticated Task Execution**
- **Multi-step Reasoning**: Can break down complex requests into actionable steps
- **Cross-platform Integration**: Works across your entire digital ecosystem
- **Adaptive Learning**: Improves performance based on your feedback and patterns

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    JARVIS ECOSYSTEM                         │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────────┐    ┌──────────────────┐              │
│  │  listener_client │    │   server.py      │              │
│  │  (Peripheral)    │◄──►│  (Brain/Hub)     │              │
│  │                  │    │                  │              │
│  │ • Wake Word      │    │ • LLM Processing │              │
│  │ • Speech-to-Text │    │ • Memory Mgmt    │              │
│  │ • Audio Capture  │    │ • Task Execution │              │
│  └─────────────────────┘    │ • Text-to-Speech │              │
│                        │                  │              │
│                        └──────────────────┘              │
│                                │                         │
│  ┌─────────────────────────────▼─────────────────────────┐ │
│  │                SKILL MODULES                          │ │
│  │  ┌──────────────┐ ┌─────────────┐ ┌─────────────────┐ │ │
│  │  │ CalendarSkill│ │ WeatherSkill│ │   GoveeSkill    │ │ │
│  │  │              │ │             │ │   (Lighting)    │ │ │
│  │  │ • Events     │ │ • Forecasts │ │ • Smart Lights  │ │ │
│  │  │ • Scheduling │ │ • Conditions│ │ • Color Control │ │ │
│  │  └──────────────┘ └─────────────┘ └─────────────────┘ │ │
│  └───────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
```

### Core Components

**🎤 Listener Client** (`ecosystem/listener_client.py`)
- Peripheral device that monitors for wake word activation
- Captures and processes audio input using advanced STT engines
- Maintains persistent connection to the central brain

**🧠 Central Brain** (`ecosystem/server.py`)
- WebSocket server that orchestrates all system functions
- Interfaces with OpenAI GPT models for natural language processing
- Manages conversation context and long-term memory
- Coordinates skill execution and response generation

**🎵 Skills Ecosystem** (`skills/`)
- Modular capabilities that extend Jarvis's functionality
- Calendar management, weather reporting, smart home control
- Designed for easy extensibility and third-party integration

## Conversation Flow: "Hey Jarvis" to Response

```
1. 🎧 WAKE WORD DETECTION
   └─ listener_client.py detects "Hey Jarvis"
   └─ Activates speech-to-text engine
   └─ Begins audio capture

2. 🗣️ SPEECH CAPTURE & PROCESSING
   └─ Continuous audio recording until silence detected
   └─ STT engine converts audio to text
   └─ Text transmitted via WebSocket to central brain

3. 🧠 INTELLIGENT PROCESSING
   └─ server.py receives text input
   └─ Adds input to conversation context/memory
   └─ Determines if specialized skills are needed
   └─ Processes through OpenAI GPT model with full context

4. ⚡ SKILL EXECUTION (if needed)
   └─ Identifies required skills (Calendar, Weather, Govee, etc.)
   └─ Executes API calls and data retrieval
   └─ Integrates results into response context

5. 💭 RESPONSE GENERATION
   └─ GPT generates contextually appropriate response
   └─ Response includes both conversational elements and action results
   └─ Streaming response begins immediately for natural interaction

6. 🔊 TEXT-TO-SPEECH OUTPUT
   └─ Response text sent to ElevenLabs TTS API
   └─ High-quality voice synthesis with emotional context
   └─ Audio streams to connected speakers
   └─ Conversation added to long-term memory for context

7. 🔄 MEMORY PERSISTENCE
   └─ Entire exchange stored for future context
   └─ Relationship patterns and preferences learned
   └─ System ready for follow-up conversation or proactive suggestions
```

## The Butler Difference

Unlike traditional voice assistants that operate in command-response loops, Jarvis is designed around the butler paradigm:

### **Traditional Voice Assistant:**
```
User: "What's the weather?"
Assistant: "It's 72 degrees and sunny"
[End of interaction]
```

### **Jarvis Butler Experience:**
```
User: "What's the weather like today?"
Jarvis: "It's currently 72 degrees and sunny, sir. Perfect conditions for your 
        usual morning run. Shall I check your calendar to see if you have time 
        before your 10 AM meeting with the development team?"
[Maintains context, suggests actions, demonstrates awareness]
```

## Technical Specifications

- **Platform**: Ubuntu 24.04.1 LTS
- **Runtime**: Python 3.12.3 (mainenv virtual environment)
- **AI Models**: OpenAI GPT-4o-mini with streaming
- **Voice Synthesis**: ElevenLabs TTS API
- **Communication**: WebSocket-based architecture
- **Memory**: Persistent conversation context with smart truncation

## Future Capabilities

This system is architected to support advanced butler functions including:

- 📧 **Email Management**: Drafting, sending, and organizing correspondence
- 📅 **Proactive Scheduling**: Intelligent calendar management and conflict resolution
- 💬 **Communication Hub**: SMS, messaging, and call management
- 🏠 **Environmental Orchestration**: Complete smart home ecosystem control
- 🤖 **Autonomous Task Execution**: Complex multi-step operations without supervision
- 📊 **Personal Analytics**: Learning and optimizing your daily patterns

---

*"I have indeed been initialized, sir. I'm online and ready."*