"""
Integration tests for all skills with comprehensive external API mocking.

Tests all skill classes with security-conscious mocking of external services.
"""

import pytest
import json
import os
import tempfile
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timedelta

# Import all skills
from skills.CalendarSkill import Calendar
from skills.WeatherSkill import Weather
from skills.GoveeSkill import GoveeSkill
from skills.NewsSkill import News
from skills.TuyaSkill import TuyaSkill


class TestCalendarSkill:
    """Integration tests for CalendarSkill."""
    
    @pytest.fixture
    def mock_calendar_deps(self, mock_config, mock_caldav):
        """Set up CalendarSkill dependencies."""
        yield {"caldav": mock_caldav, "config": mock_config}
    
    def test_calendar_initialization(self, mock_calendar_deps):
        """Test Calendar class initializes correctly."""
        calendar_skill = Calendar()
        
        # Should have initialized CalDAV client
        assert calendar_skill.client is not None
        assert calendar_skill.principal is not None
        assert calendar_skill.calendars is not None
    
    def test_get_events_for_n_days(self, mock_calendar_deps):
        """Test getting calendar events for N days."""
        calendar_skill = Calendar()
        
        # Test getting events for 7 days
        result = calendar_skill.get_events_for_n_days(7)
        
        # Should return JSON string
        assert isinstance(result, str)
        data = json.loads(result)
        assert "range_start" in data
        assert "range_end" in data
        assert "events" in data
        assert isinstance(data["events"], list)
    
    def test_get_events_date_range(self, mock_calendar_deps):
        """Test that date range is calculated correctly."""
        calendar_skill = Calendar()
        
        # Mock the entire datetime module
        with patch('skills.CalendarSkill.datetime') as mock_datetime_module:
            mock_now = datetime(2024, 1, 15, 10, 0, 0)
            # Set up mock datetime module
            mock_datetime_module.datetime.now.return_value = mock_now
            mock_datetime_module.timedelta = timedelta  # Keep real timedelta
            # Keep the real datetime class for isinstance checks
            mock_datetime_module.datetime = datetime
            # Override just the now method
            mock_datetime_module.datetime.now = Mock(return_value=mock_now)
            
            result = calendar_skill.get_events_for_n_days(5)
            
            data = json.loads(result)
            assert data["range_start"] == "2024-01-15T10:00:00"
            assert data["range_end"] == "2024-01-20T10:00:00"
    
    def test_build_calendar_input_n_days(self, mock_calendar_deps, test_prompts):
        """Test building calendar input for conversation."""
        with patch('builtins.open', mock_open_with_calendar_prompt(test_prompts)):
            calendar_skill = Calendar()
            
            result = calendar_skill.build_calendar_input_n_days(7, "test_client")
            
            assert isinstance(result, str)
            assert "test_client" in result or "Today is" in result
            assert "7" in result or "days" in result
    
    def test_calendar_execute_method(self, mock_calendar_deps):
        """Test calendar execute method for standardized interface."""
        calendar_skill = Calendar()
        
        # Test get_events_for_n_days action
        payload = {
            "skill": "CalendarSkill",
            "action": "get_events_for_n_days",
            "params": {"num_days": 5}
        }
        
        result = calendar_skill.execute(payload)
        
        assert result["success"] is True
        assert result["action"] == "get_events_for_n_days"
        assert "result" in result
    
    def test_calendar_execute_invalid_action(self, mock_calendar_deps):
        """Test calendar execute with invalid action."""
        calendar_skill = Calendar()
        
        payload = {
            "skill": "CalendarSkill", 
            "action": "invalid_action",
            "params": {}
        }
        
        result = calendar_skill.execute(payload)
        
        assert result["success"] is False
        assert "not supported" in result["error"]


class TestWeatherSkill:
    """Integration tests for WeatherSkill."""
    
    @pytest.fixture
    def mock_weather_deps(self, mock_config, mock_requests):
        """Set up WeatherSkill dependencies."""
        yield {"requests": mock_requests, "config": mock_config}
    
    def test_weather_initialization(self, mock_weather_deps):
        """Test Weather class initializes correctly."""
        weather_skill = Weather()
        
        # Should have set coordinates
        assert weather_skill.home_coordinates == (39.422567, -104.880859)
        assert weather_skill.work_coordinates == (39.601768, -104.890635)
        
        # Should have fetched temperature data
        assert weather_skill.home_high is not None
        assert weather_skill.work_high is not None
    
    def test_weather_api_calls(self, mock_weather_deps):
        """Test that weather API calls are made correctly."""
        with patch('skills.WeatherSkill.get_daily_high') as mock_get_high:
            mock_get_high.return_value = 75
            
            weather_skill = Weather()
            
            # Should have called get_daily_high for both locations
            assert mock_get_high.call_count == 2
            
            # Check call arguments
            calls = mock_get_high.call_args_list
            assert calls[0][0][0] == (39.422567, -104.880859)  # Home coordinates
            assert calls[1][0][0] == (39.601768, -104.890635)  # Work coordinates
    
    def test_build_weather_input_today(self, mock_weather_deps, test_prompts):
        """Test building weather input for conversation."""
        with patch('builtins.open', mock_open_with_weather_prompt(test_prompts)):
            weather_skill = Weather()
            weather_skill.home_high = 75
            weather_skill.work_high = 73
            
            result = weather_skill.build_weather_input_today("test_client")
            
            assert isinstance(result, str)
            assert "75" in result  # Home temperature
            assert "73" in result  # Work temperature
    
    def test_weather_execute_method(self, mock_weather_deps):
        """Test weather execute method."""
        weather_skill = Weather()
        
        payload = {
            "skill": "WeatherSkill",
            "action": "build_weather_input_today",
            "params": {"client_name": "test_user"}
        }
        
        with patch('builtins.open', mock_open_with_weather_prompt("test")):
            result = weather_skill.execute(payload)
        
        assert result["success"] is True
        assert result["action"] == "build_weather_input_today"


class TestGoveeSkill:
    """Integration tests for GoveeSkill."""
    
    @pytest.fixture
    def mock_govee_deps(self, mock_config, mock_requests):
        """Set up GoveeSkill dependencies."""
        yield {"requests": mock_requests, "config": mock_config}
    
    def test_govee_initialization(self, mock_govee_deps):
        """Test GoveeSkill initializes correctly."""
        govee_skill = GoveeSkill()
        
        assert govee_skill.api_key == "test_govee_key_12345"
        assert govee_skill.base_url == "https://openapi.api.govee.com"
        assert "Govee-API-Key" in govee_skill.headers
        assert govee_skill.device_cache is not None
    
    def test_govee_get_devices(self, mock_govee_deps):
        """Test getting Govee devices."""
        govee_skill = GoveeSkill()
        
        result = govee_skill.get_devices("developer")
        
        assert result is not None
        assert "devices" in result
        assert "total_count" in result
    
    def test_govee_get_devices_jarvis_format(self, mock_govee_deps):
        """Test getting devices in Jarvis format."""
        govee_skill = GoveeSkill()
        
        result = govee_skill.get_devices("jarvis")
        
        assert result is not None
        assert "plugs" in result
        assert "led_strips" in result
    
    def test_govee_turn_on_device_success(self, mock_govee_deps):
        """Test turning on device successfully."""
        govee_skill = GoveeSkill()
        
        # Mock device in cache
        govee_skill.device_cache = {
            "test lamp": {
                "sku": "test_sku",
                "device": "test_device",
                "device_type": "led_strip",
                "online": True
            }
        }
        
        result = govee_skill.turn_on_device("test lamp")
        
        assert result is True
    
    def test_govee_turn_off_device_success(self, mock_govee_deps):
        """Test turning off device successfully.""" 
        govee_skill = GoveeSkill()
        
        # Mock device in cache
        govee_skill.device_cache = {
            "test plug": {
                "sku": "test_sku",
                "device": "test_device",
                "device_type": "plug",
                "online": True
            }
        }
        
        result = govee_skill.turn_off_device("test plug")
        
        assert result is True
    
    def test_govee_device_not_found(self, mock_govee_deps):
        """Test device not found scenario."""
        govee_skill = GoveeSkill()
        
        result = govee_skill.turn_on_device("nonexistent device")
        
        assert result is False
    
    def test_govee_execute_method(self, mock_govee_deps):
        """Test Govee execute method."""
        govee_skill = GoveeSkill()
        
        payload = {
            "skill": "GoveeSkill",
            "action": "get_devices",
            "params": {"format_type": "developer"}
        }
        
        result = govee_skill.execute(payload)
        
        assert result["success"] is True
        assert result["action"] == "get_devices"
        assert "result" in result


class TestNewsSkill:
    """Integration tests for NewsSkill."""
    
    @pytest.fixture
    def mock_news_deps(self, mock_config, mock_requests, test_artifacts):
        """Set up NewsSkill dependencies."""
        yield {"requests": mock_requests, "config": mock_config, "artifacts": test_artifacts}
    
    def test_news_initialization(self, mock_news_deps):
        """Test News class initializes correctly."""
        news_skill = News()
        
        assert news_skill.api_key == "test_newsapi_key_12345"
        assert news_skill.base_url == "https://newsapi.org/v2/top-headlines"
        assert news_skill.max_stories == 3
    
    def test_news_get_headlines_voice(self, mock_news_deps, test_prompts):
        """Test getting news headlines for voice."""
        with patch('builtins.open', mock_open_with_news_prompt(test_prompts)):
            news_skill = News()
            
            result = news_skill.get_news_headlines_voice("technology", 3, "us")
            
            assert isinstance(result, str)
            assert len(result) > 0
    
    def test_news_get_headlines_display(self, mock_news_deps):
        """Test getting news headlines for display."""
        news_skill = News()
        
        result = news_skill.get_news_headlines_display("technology", 3, "us")
        
        assert result["success"] is True
        assert "articles" in result
        assert isinstance(result["articles"], list)
    
    def test_news_blacklist_filtering(self, mock_news_deps, test_artifacts):
        """Test news blacklist filtering."""
        with patch('os.path.exists', return_value=True), \
             patch('builtins.open', mock_open_with_news_files(test_artifacts)):
            
            news_skill = News()
            
            # Mock articles with blacklisted content
            test_articles = [
                {"title": "Celebrity Gossip News", "description": "Some gossip"},
                {"title": "Technology Update", "description": "Tech news"}
            ]
            
            filtered = news_skill._filter_articles_by_blacklist(test_articles)
            
            # Should filter out celebrity gossip
            assert len(filtered) == 1
            assert "Technology" in filtered[0]["title"]
    
    def test_news_execute_method(self, mock_news_deps):
        """Test News execute method."""
        news_skill = News()
        
        payload = {
            "skill": "NewsSkill",
            "action": "get_news_headlines_display",
            "params": {"keyword": "tech", "num_stories": 5}
        }
        
        result = news_skill.execute(payload)
        
        assert result["success"] is True
        assert result["action"] == "get_news_headlines_display"


class TestTuyaSkill:
    """Integration tests for TuyaSkill."""
    
    @pytest.fixture
    def mock_tuya_deps(self, mock_config, mock_tinytuya, test_artifacts):
        """Set up TuyaSkill dependencies."""
        yield {"tinytuya": mock_tinytuya, "config": mock_config, "artifacts": test_artifacts}
    
    def test_tuya_initialization(self, mock_tuya_deps, test_artifacts):
        """Test TuyaSkill initializes correctly."""
        with patch('os.path.exists', return_value=True), \
             patch('builtins.open', mock_open_with_devices_json(test_artifacts)):
            
            tuya_skill = TuyaSkill()
            
            assert len(tuya_skill.devices) > 0
            assert len(tuya_skill.device_connections) >= 0
    
    def test_tuya_load_local_devices(self, mock_tuya_deps, test_artifacts):
        """Test loading local Tuya devices."""
        with patch('os.path.exists', return_value=True), \
             patch('builtins.open', mock_open_with_devices_json(test_artifacts)):
            
            tuya_skill = TuyaSkill()
            
            # Should have loaded test device
            assert "test curtain" in tuya_skill.devices
            device_info = tuya_skill.devices["test curtain"]
            assert device_info["id"] == "test_device_123"
            assert device_info["is_blind"] is True
    
    def test_tuya_open_blind_success(self, mock_tuya_deps, test_artifacts):
        """Test opening blind successfully."""
        with patch('os.path.exists', return_value=True), \
             patch('builtins.open', mock_open_with_devices_json(test_artifacts)):
            
            tuya_skill = TuyaSkill()
            
            result = tuya_skill.open_blind("test curtain")
            
            assert result is True
    
    def test_tuya_close_blind_success(self, mock_tuya_deps, test_artifacts):
        """Test closing blind successfully."""
        with patch('os.path.exists', return_value=True), \
             patch('builtins.open', mock_open_with_devices_json(test_artifacts)):
            
            tuya_skill = TuyaSkill()
            
            result = tuya_skill.close_blind("test curtain")
            
            assert result is True
    
    def test_tuya_control_blind_generic(self, mock_tuya_deps, test_artifacts):
        """Test generic blind control method."""
        with patch('os.path.exists', return_value=True), \
             patch('builtins.open', mock_open_with_devices_json(test_artifacts)):
            
            tuya_skill = TuyaSkill()
            
            # Test different action mappings
            assert tuya_skill.control_blind("test curtain", "open") is True
            assert tuya_skill.control_blind("test curtain", "up") is True
            assert tuya_skill.control_blind("test curtain", "close") is True
            assert tuya_skill.control_blind("test curtain", "down") is True
    
    def test_tuya_get_blind_status(self, mock_tuya_deps, test_artifacts):
        """Test getting blind status."""
        with patch('os.path.exists', return_value=True), \
             patch('builtins.open', mock_open_with_devices_json(test_artifacts)):
            
            tuya_skill = TuyaSkill()
            
            result = tuya_skill.get_blind_status("test curtain")
            
            assert result is not None
            assert "online" in result
            assert "position" in result
    
    def test_tuya_get_devices(self, mock_tuya_deps, test_artifacts):
        """Test getting Tuya devices list."""
        with patch('os.path.exists', return_value=True), \
             patch('builtins.open', mock_open_with_devices_json(test_artifacts)):
            
            tuya_skill = TuyaSkill()
            
            result = tuya_skill.get_devices("jarvis")
            
            assert result is not None
            assert "blinds" in result
            assert "other_devices" in result
    
    def test_tuya_execute_method(self, mock_tuya_deps, test_artifacts):
        """Test Tuya execute method."""
        with patch('os.path.exists', return_value=True), \
             patch('builtins.open', mock_open_with_devices_json(test_artifacts)):
            
            tuya_skill = TuyaSkill()
            
            payload = {
                "skill": "TuyaSkill",
                "action": "open_blind",
                "params": {"device_name": "test curtain"}
            }
            
            result = tuya_skill.execute(payload)
            
            assert result["success"] is True
            assert result["action"] == "open_blind"


# Helper functions for mocking file operations
def mock_open_with_calendar_prompt(prompts_dir):
    """Mock open for calendar prompt files."""
    def mock_open_func(filename, *args, **kwargs):
        if "calendar_summarizer" in filename:
            return Mock(readlines=lambda: ["Today is __TODAY__. Next __NUMBER_OF_DAYS__ days:"])
        raise FileNotFoundError(f"File not found: {filename}")
    return mock_open_func


def mock_open_with_weather_prompt(prompts_dir):
    """Mock open for weather prompt files."""
    def mock_open_func(filename, *args, **kwargs):
        if "weather_prompt" in filename:
            return Mock(
                readlines=lambda: ["Home: __HOME_TEMP__, Work: __WORK_TEMP__"]
            )
        raise FileNotFoundError(f"File not found: {filename}")
    return mock_open_func


def mock_open_with_news_prompt(prompts_dir):
    """Mock open for news prompt files."""
    def mock_open_func(filename, *args, **kwargs):
        if "news_voice_prompt" in filename:
            return Mock(read=lambda: "Here are today's news headlines:")
        raise FileNotFoundError(f"File not found: {filename}")
    return mock_open_func


def mock_open_with_news_files(artifacts_dir):
    """Mock open for news filtering files."""
    def mock_open_func(filename, *args, **kwargs):
        if "news_blacklist.txt" in filename:
            return Mock(__enter__=lambda x: Mock(
                __iter__=lambda: iter(["celebrity\n", "gossip\n", "scandal\n"])
            ), __exit__=lambda *args: None)
        elif "news_whitelist.txt" in filename:
            return Mock(__enter__=lambda x: Mock(
                __iter__=lambda: iter(["technology\n", "science\n"])
            ), __exit__=lambda *args: None)
        raise FileNotFoundError(f"File not found: {filename}")
    return mock_open_func


def mock_open_with_devices_json(artifacts_dir):
    """Mock open for Tuya devices.json file."""
    def mock_open_func(filename, *args, **kwargs):
        if "devices.json" in filename:
            devices_data = [
                {
                    "name": "test curtain",
                    "id": "test_device_123",
                    "key": "test_key_123",
                    "ip": "192.168.1.100",
                    "category": "cl",
                    "version": "3.3"
                }
            ]
            return Mock(__enter__=lambda x: Mock(
                read=lambda: json.dumps(devices_data)
            ), __exit__=lambda *args: None)
        raise FileNotFoundError(f"File not found: {filename}")
    return mock_open_func