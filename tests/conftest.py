"""
Pytest configuration and fixtures for Jarvis Home Assistant test suite.

This file provides secure, isolated testing infrastructure with mocked external dependencies.
"""

import pytest
import tempfile
import shutil
import os
import asyncio
import json
import threading
import time
from unittest.mock import Mock, MagicMock, patch
from pathlib import Path

# Apply global patches to prevent real API calls during test imports
def pytest_configure(config):
    """Configure pytest with global patches."""
    # Mock OpenAI to prevent real API calls during imports
    openai_patcher = patch('openai.OpenAI')
    mock_openai_class = openai_patcher.start()
    mock_client = Mock()
    
    # Mock streaming response for initialization calls
    mock_chunk = Mock()
    mock_chunk.choices = [Mock()]
    mock_chunk.choices[0].delta = Mock()
    mock_chunk.choices[0].delta.content = "Hello, sir."
    mock_chunk.choices[0].finish_reason = None
    
    mock_final_chunk = Mock()
    mock_final_chunk.choices = [Mock()]
    mock_final_chunk.choices[0].delta = Mock()
    mock_final_chunk.choices[0].delta.content = None
    mock_final_chunk.choices[0].finish_reason = "stop"
    
    mock_client.chat.completions.create.return_value = [mock_chunk, mock_final_chunk]
    mock_openai_class.return_value = mock_client
    
    # Mock Config to prevent real config file reads during imports
    config_patcher = patch('classes.Config.Config')
    mock_config_class = config_patcher.start()
    mock_config_instance = Mock()
    
    def get_key_side_effect(bucket, key):
        return TEST_CONFIG.get(bucket, {}).get(key, f"test_{key}")
    
    mock_config_instance.get_key.side_effect = get_key_side_effect
    mock_config_class.return_value = mock_config_instance
    
    # Store the patchers to clean them up later
    config._openai_patcher = openai_patcher
    config._config_patcher = config_patcher

def pytest_unconfigure(config):
    """Clean up global patches."""
    if hasattr(config, '_openai_patcher'):
        config._openai_patcher.stop()
    if hasattr(config, '_config_patcher'):
        config._config_patcher.stop()

# Test configuration constants (different from production)
TEST_PORT = 8002  # Different from production port 8001
TEST_BRAIN_PORT = 8003
TEST_TELEGRAM_PORT = 8004

# Mock API keys for testing (not real keys)
TEST_CONFIG = {
    "API_KEYS": {
        "eleven_labs_tts": "test_elevenlabs_key_12345",
        "pico_labs": "test_pico_key_12345", 
        "openapi": "test_openai_key_12345",
        "govee": "test_govee_key_12345",
        "newsapi": "test_newsapi_key_12345",
        "twilio_sid": "test_twilio_sid_12345",
        "twilio-token": "test_twilio_token_12345",
        "telegram-api": "test_telegram_api_12345"
    },
    "DATABASE_CONFIG": {},
    "PERIPHERALS_CONFIG": {
        "jarvis_ip": "127.0.0.1",
        "jarvis_port": str(TEST_PORT)
    },
    "CALENDAR_CONFIG": {
        "username": "test@example.com",
        "pass": "test_calendar_password"
    }
}

@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()

@pytest.fixture(scope="function")
def temp_dir():
    """Create temporary directory for test artifacts."""
    temp_dir = tempfile.mkdtemp(prefix="jarvis_test_")
    yield temp_dir
    shutil.rmtree(temp_dir, ignore_errors=True)

@pytest.fixture(scope="function")
def test_config_file(temp_dir):
    """Create test configuration file with mock API keys."""
    config_content = []
    for section, values in TEST_CONFIG.items():
        config_content.append(f"[{section}]")
        for key, value in values.items():
            config_content.append(f"{key} = {value}")
        config_content.append("")
    
    config_path = os.path.join(temp_dir, "test_conf.conf")
    with open(config_path, "w") as f:
        f.write("\n".join(config_content))
    
    return config_path

@pytest.fixture(scope="function")
def mock_config(test_config_file):
    """Mock Config class to use test configuration."""
    with patch('classes.Config.Config') as mock_config_class:
        config_instance = Mock()
        
        def get_key_side_effect(bucket, key):
            return TEST_CONFIG.get(bucket, {}).get(key, f"test_{key}")
        
        config_instance.get_key.side_effect = get_key_side_effect
        mock_config_class.return_value = config_instance
        yield config_instance

@pytest.fixture(scope="function")
def test_memory_db(temp_dir):
    """Create temporary ChromaDB for testing."""
    memory_db_path = os.path.join(temp_dir, "test_memory_db")
    os.makedirs(memory_db_path, exist_ok=True)
    
    # Mock ChromaDB to use test directory
    with patch('classes.MemoryClass.chromadb') as mock_chromadb:
        mock_client = Mock()
        mock_collection = Mock()
        
        # Mock collection methods
        mock_collection.count.return_value = 0
        mock_collection.add = Mock()
        mock_collection.query.return_value = {"documents": [[]], "distances": [[]]}
        mock_collection.get.return_value = {"ids": [], "documents": []}
        mock_collection.delete = Mock()
        
        mock_client.get_or_create_collection.return_value = mock_collection
        mock_chromadb.PersistentClient.return_value = mock_client
        
        yield {
            "path": memory_db_path,
            "client": mock_client,
            "collection": mock_collection
        }

@pytest.fixture(scope="function")
def mock_openai():
    """Mock OpenAI API calls."""
    with patch('openai.OpenAI') as mock_openai_class:
        mock_client = Mock()
        
        # Mock chat completions for streaming
        mock_chunk = Mock()
        mock_chunk.choices = [Mock()]
        mock_chunk.choices[0].delta = Mock()
        mock_chunk.choices[0].delta.content = "Test response from Jarvis"
        mock_chunk.choices[0].finish_reason = None
        
        # Create a final chunk to end the stream
        mock_final_chunk = Mock()
        mock_final_chunk.choices = [Mock()]
        mock_final_chunk.choices[0].delta = Mock()
        mock_final_chunk.choices[0].delta.content = None
        mock_final_chunk.choices[0].finish_reason = "stop"
        
        # Mock the streaming response
        mock_client.chat.completions.create.return_value = [mock_chunk, mock_final_chunk]
        mock_openai_class.return_value = mock_client
        
        yield mock_client

@pytest.fixture(scope="function") 
def mock_elevenlabs():
    """Mock ElevenLabs TTS API."""
    with patch('elevenlabs.ElevenLabs') as mock_elevenlabs_class:
        mock_client = Mock()
        mock_client.text_to_speech.convert_as_stream.return_value = b"mock_audio_data"
        mock_elevenlabs_class.return_value = mock_client
        
        # Mock stream function
        with patch('elevenlabs.stream') as mock_stream:
            mock_stream.return_value = None
            yield mock_client

@pytest.fixture(scope="function")
def mock_requests():
    """Mock HTTP requests for external APIs."""
    with patch('requests.get') as mock_get, patch('requests.post') as mock_post:
        # Weather API mock response
        weather_response = Mock()
        weather_response.json.return_value = {
            "daily": {"temperature_2m_max": [75]}
        }
        weather_response.raise_for_status.return_value = None
        
        # News API mock response
        news_response = Mock()
        news_response.json.return_value = {
            "status": "ok",
            "articles": [
                {
                    "title": "Test News Article",
                    "description": "Test description",
                    "url": "https://test.com/article1",
                    "source": {"name": "Test Source"}
                }
            ]
        }
        news_response.raise_for_status.return_value = None
        
        # Govee API mock response  
        govee_response = Mock()
        govee_response.status_code = 200
        govee_response.json.return_value = {
            "code": 200,
            "data": [
                {
                    "sku": "test_sku",
                    "device": "test_device_id",
                    "deviceName": "test lamp",
                    "type": "light",
                    "capabilities": [{"type": "devices.capabilities.on_off"}]
                }
            ]
        }
        
        # Configure mock responses based on URL
        def get_side_effect(url, *args, **kwargs):
            if "open-meteo.com" in url:
                return weather_response
            elif "newsapi.org" in url:
                return news_response
            elif "govee.com" in url:
                return govee_response
            else:
                mock_resp = Mock()
                mock_resp.json.return_value = {"status": "ok"}
                mock_resp.raise_for_status.return_value = None
                return mock_resp
        
        def post_side_effect(url, *args, **kwargs):
            if "govee.com" in url:
                return govee_response
            else:
                mock_resp = Mock()
                mock_resp.status_code = 200
                mock_resp.json.return_value = {"code": 200}
                return mock_resp
        
        mock_get.side_effect = get_side_effect
        mock_post.side_effect = post_side_effect
        
        yield {"get": mock_get, "post": mock_post}

@pytest.fixture(scope="function")
def mock_caldav():
    """Mock CalDAV client for calendar integration."""
    with patch('skills.CalendarSkill.DAVClient') as mock_caldav_class:
        mock_client = Mock()
        mock_principal = Mock()
        mock_calendar = Mock()
        mock_event = Mock()
        
        # Mock event data
        mock_vobject = Mock()
        mock_vevent = Mock()
        mock_vevent.summary.value = "Test Meeting"
        mock_vevent.dtstart.value = "2024-01-15T10:00:00"
        mock_vevent.dtend.value = "2024-01-15T11:00:00"
        mock_vobject.vevent = mock_vevent
        mock_event.vobject_instance = mock_vobject
        
        mock_calendar.date_search.return_value = [mock_event]
        mock_principal.calendars.return_value = [mock_calendar]
        mock_client.principal.return_value = mock_principal
        mock_caldav_class.return_value = mock_client
        
        yield mock_client

@pytest.fixture(scope="function")
def mock_tinytuya():
    """Mock TinyTuya for smart home device control."""
    with patch('tinytuya.Device') as mock_device_class:
        mock_device = Mock()
        mock_device.status.return_value = {
            "dps": {"101": 50, "102": "STOP", "103": False}
        }
        mock_device.set_value.return_value = {"dps": {"101": 0}}
        mock_device_class.return_value = mock_device
        
        yield mock_device

@pytest.fixture(scope="function")
def mock_audio():
    """Mock audio-related libraries (PyAudio, sounddevice, etc)."""
    with patch('pyaudio.PyAudio') as mock_pyaudio, \
         patch('sounddevice.InputStream') as mock_sounddevice, \
         patch('pygame.mixer') as mock_pygame:
        
        # Mock PyAudio
        mock_audio_instance = Mock()
        mock_audio_instance.get_device_count.return_value = 2
        mock_audio_instance.get_device_info_by_index.return_value = {
            "name": "PULSE", "maxInputChannels": 1, "index": 0
        }
        mock_stream = Mock()
        mock_audio_instance.open.return_value = mock_stream
        mock_pyaudio.return_value = mock_audio_instance
        
        # Mock sounddevice
        mock_stream_sd = Mock()
        mock_sounddevice.return_value = mock_stream_sd
        
        # Mock pygame mixer
        mock_pygame.init.return_value = None
        mock_pygame.music.load.return_value = None
        mock_pygame.music.play.return_value = None
        mock_pygame.music.get_busy.return_value = False
        mock_pygame.quit.return_value = None
        
        yield {
            "pyaudio": mock_audio_instance,
            "sounddevice": mock_stream_sd,
            "pygame": mock_pygame
        }

@pytest.fixture(scope="function")
def mock_sentence_transformers():
    """Mock SentenceTransformers for embeddings."""
    with patch('sentence_transformers.SentenceTransformer') as mock_st:
        mock_model = Mock()
        mock_model.encode.return_value = [0.1, 0.2, 0.3, 0.4, 0.5] * 100  # Mock embedding
        mock_st.return_value = mock_model
        yield mock_model

@pytest.fixture(scope="function")
def test_artifacts(temp_dir):
    """Create test artifact files."""
    artifacts_dir = os.path.join(temp_dir, "artifacts")
    os.makedirs(artifacts_dir, exist_ok=True)
    
    # Create test files
    files = {
        "activation_keys.txt": ["test", "device", "weather", "calendar"],
        "news_whitelist.txt": ["technology", "science", "business"],
        "news_blacklist.txt": ["celebrity", "gossip", "scandal"],
        "devices.json": [
            {
                "name": "test curtain",
                "id": "test_device_123",
                "key": "test_key_123",
                "ip": "192.168.1.100",
                "category": "cl",
                "version": "3.3"
            }
        ]
    }
    
    for filename, content in files.items():
        filepath = os.path.join(artifacts_dir, filename)
        if filename.endswith('.json'):
            with open(filepath, 'w') as f:
                json.dump(content, f)
        else:
            with open(filepath, 'w') as f:
                f.write('\n'.join(content))
    
    return artifacts_dir

@pytest.fixture(scope="function")
def test_prompts(temp_dir):
    """Create test prompt files."""
    prompts_dir = os.path.join(temp_dir, "prompts")
    os.makedirs(prompts_dir, exist_ok=True)
    
    prompts = {
        "initial_prompt_compartmentalized_with_json.txt": "You are Jarvis, a helpful AI assistant.",
        "calendar_summarizer_n_days_more_casual.txt": "Today is __TODAY__. Here are your events for the next __NUMBER_OF_DAYS__ days:",
        "weather_prompt.txt": "The temperature at home is __HOME_TEMP__ and at work is __WORK_TEMP__.",
        "news_voice_prompt.txt": "Here are today's news headlines:",
        "wake_up_prompt.txt": "Wake up! Today is __TODAY__."
    }
    
    for filename, content in prompts.items():
        filepath = os.path.join(prompts_dir, filename)
        with open(filepath, 'w') as f:
            f.write(content)
    
    return prompts_dir

@pytest.fixture(scope="function")
def isolated_test_environment(temp_dir, test_config_file, test_artifacts, test_prompts):
    """Create completely isolated test environment."""
    # Change working directory to temp directory for test isolation
    old_cwd = os.getcwd()
    os.chdir(temp_dir)
    
    # Mock file paths to use test directories
    with patch('classes.Config.Config') as mock_config:
        config_instance = Mock()
        def get_key_side_effect(bucket, key):
            return TEST_CONFIG.get(bucket, {}).get(key, f"test_{key}")
        config_instance.get_key.side_effect = get_key_side_effect
        mock_config.return_value = config_instance
        
        # Patch file operations to use test directories
        with patch('builtins.open', mock_open_with_files(temp_dir)):
            yield {
                "temp_dir": temp_dir,
                "config": config_instance,
                "artifacts_dir": test_artifacts,
                "prompts_dir": test_prompts
            }
    
    # Restore working directory
    os.chdir(old_cwd)

def mock_open_with_files(base_dir):
    """Create mock open function that redirects file operations to test directory."""
    original_open = open
    
    def mock_open_func(filename, *args, **kwargs):
        # If it's a relative path, make it relative to base_dir
        if not os.path.isabs(filename):
            filename = os.path.join(base_dir, filename)
        return original_open(filename, *args, **kwargs)
    
    return mock_open_func

# Test data constants
TEST_CONVERSATION_HISTORY = [
    {"role": "user", "content": "Hello Jarvis"},
    {"role": "assistant", "content": "Hello! How can I help you today?"}
]

TEST_CALENDAR_EVENT = {
    "title": "Test Meeting",
    "date": "Monday, January 15",
    "start": "10:00 AM",
    "end": "11:00 AM",
    "location": "Conference Room A",
    "all_day": False,
    "notes": "Quarterly review meeting"
}

TEST_WEATHER_DATA = {
    "home_high": 75,
    "work_high": 73
}

TEST_NEWS_ARTICLES = [
    {
        "title": "Test Technology News",
        "description": "Important tech development",
        "url": "https://test.com/tech1",
        "source": {"name": "Tech News"}
    }
]

TEST_DEVICE_STATUS = {
    "online": True,
    "position": 50,
    "control": "STOP",
    "moving": False
}