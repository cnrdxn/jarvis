"""
Unit tests for classes.SkillsRegistry module.

Tests the skills registry system with comprehensive skill mocking.
"""

import pytest
import logging
from unittest.mock import Mock, patch, MagicMock
from classes.SkillsRegistry import SkillsRegistry


class TestSkillsRegistry:
    """Test cases for SkillsRegistry class."""
    
    @pytest.fixture
    def mock_skills(self):
        """Create mock skill instances."""
        # Mock GoveeSkill
        mock_govee = Mock()
        mock_govee.turn_on_device = Mock(return_value=True)
        mock_govee.turn_off_device = Mock(return_value=False)
        mock_govee.get_devices = Mock(return_value={"devices": []})
        mock_govee.device_cache = {"test lamp": {"sku": "test", "device": "test_id"}}
        
        # Mock CalendarSkill
        mock_calendar = Mock()
        mock_calendar.get_events_for_n_days = Mock(return_value='{"events": []}')
        mock_calendar.build_calendar_input_n_days = Mock(return_value="Calendar summary")
        
        # Mock WeatherSkill
        mock_weather = Mock()
        mock_weather.build_weather_input_today = Mock(return_value="Weather info")
        
        # Mock NewsSkill
        mock_news = Mock()
        mock_news.get_news_headlines_voice = Mock(return_value="News headlines")
        mock_news.get_news_headlines_display = Mock(return_value={"articles": []})
        
        # Mock TuyaSkill
        mock_tuya = Mock()
        mock_tuya.open_blind = Mock(return_value=True)
        mock_tuya.close_blind = Mock(return_value=True)
        mock_tuya.get_devices = Mock(return_value={"devices": []})
        mock_tuya.device_cache = {"test curtain": {"id": "test_id", "is_blind": True}}
        
        return {
            "GoveeSkill": mock_govee,
            "CalendarSkill": mock_calendar,
            "WeatherSkill": mock_weather,
            "NewsSkill": mock_news,
            "TuyaSkill": mock_tuya
        }
    
    @pytest.fixture
    def mock_skill_modules(self, mock_skills):
        """Mock skill module imports."""
        def mock_import_module(module_name):
            mock_module = Mock()
            
            if module_name == 'skills.GoveeSkill':
                mock_module.GoveeSkill = lambda: mock_skills["GoveeSkill"]
            elif module_name == 'skills.CalendarSkill':
                mock_module.Calendar = lambda: mock_skills["CalendarSkill"]
            elif module_name == 'skills.WeatherSkill':
                mock_module.Weather = lambda: mock_skills["WeatherSkill"]
            elif module_name == 'skills.NewsSkill':
                mock_module.News = lambda: mock_skills["NewsSkill"]
            elif module_name == 'skills.TuyaSkill':
                mock_module.TuyaSkill = lambda: mock_skills["TuyaSkill"]
            
            return mock_module
        
        return mock_import_module
    
    def test_skills_registry_initialization(self, mock_skill_modules):
        """Test SkillsRegistry initializes and loads skills correctly."""
        with patch('importlib.import_module', side_effect=mock_skill_modules):
            registry = SkillsRegistry()
            
            # Should have loaded all skill classes
            assert len(registry.skills) == 5
            assert "GoveeSkill" in registry.skills
            assert "CalendarSkill" in registry.skills
            assert "WeatherSkill" in registry.skills
            assert "NewsSkill" in registry.skills
            assert "TuyaSkill" in registry.skills
            
            # Should have generated function tools
            assert len(registry.function_tools) > 0
    
    def test_load_skills_success(self, mock_skill_modules):
        """Test successful skill loading."""
        with patch('importlib.import_module', side_effect=mock_skill_modules):
            registry = SkillsRegistry()
            skills = registry._load_skills()
            
            assert len(skills) == 5
            for skill_name in ["GoveeSkill", "CalendarSkill", "WeatherSkill", "NewsSkill", "TuyaSkill"]:
                assert skill_name in skills
                assert skills[skill_name] is not None
    
    def test_load_skills_with_import_error(self, mock_skill_modules):
        """Test skill loading with import errors."""
        def failing_import(module_name):
            if module_name == 'skills.GoveeSkill':
                raise ImportError("Module not found")
            return mock_skill_modules(module_name)
        
        with patch('importlib.import_module', side_effect=failing_import), \
             patch('logging.error') as mock_log_error:
            
            registry = SkillsRegistry()
            
            # Should have loaded 4 skills (excluding GoveeSkill)
            assert len(registry.skills) == 4
            assert "GoveeSkill" not in registry.skills
            assert "CalendarSkill" in registry.skills
            
            # Should have logged the error
            mock_log_error.assert_called()
    
    def test_generate_function_tools(self, mock_skill_modules):
        """Test function tools generation from skills."""
        with patch('importlib.import_module', side_effect=mock_skill_modules):
            registry = SkillsRegistry()
            function_tools = registry._generate_function_tools()
            
            assert len(function_tools) > 0
            
            # Check that function tools have correct structure
            for tool in function_tools:
                assert tool["type"] == "function"
                assert "function" in tool
                assert "name" in tool["function"]
                assert "description" in tool["function"]
                assert "parameters" in tool["function"]
    
    def test_govee_device_names_integration(self, mock_skill_modules, mock_skills):
        """Test Govee device names are integrated into function schemas."""
        # Set up device cache
        mock_skills["GoveeSkill"].device_cache = {
            "living room lamp": {"sku": "test1", "device": "dev1"},
            "bedroom light": {"sku": "test2", "device": "dev2"}
        }
        
        with patch('importlib.import_module', side_effect=mock_skill_modules):
            registry = SkillsRegistry()
            
            # Find GoveeSkill device control functions
            govee_functions = [
                tool for tool in registry.function_tools 
                if tool["function"]["name"].startswith("GoveeSkill_turn_")
            ]
            
            assert len(govee_functions) > 0
            
            # Check that device names are included in parameter descriptions
            for func in govee_functions:
                device_param = func["function"]["parameters"]["properties"].get("device_name")
                if device_param:
                    description = device_param.get("description", "")
                    assert "living room lamp" in description or "bedroom light" in description
    
    def test_tuya_device_names_integration(self, mock_skill_modules, mock_skills):
        """Test Tuya device names are integrated into function schemas."""
        # Set up device cache
        mock_skills["TuyaSkill"].device_cache = {
            "bedroom curtain": {"id": "curtain1", "is_blind": True},
            "living room blind": {"id": "blind1", "is_blind": True}
        }
        
        with patch('importlib.import_module', side_effect=mock_skill_modules):
            registry = SkillsRegistry()
            
            # Find TuyaSkill functions
            tuya_functions = [
                tool for tool in registry.function_tools 
                if tool["function"]["name"].startswith("TuyaSkill_")
            ]
            
            assert len(tuya_functions) > 0
            
            # Check that device names are included
            for func in tuya_functions:
                device_param = func["function"]["parameters"]["properties"].get("device_name")
                if device_param:
                    description = device_param.get("description", "")
                    assert "bedroom curtain" in description or "living room blind" in description
    
    def test_extract_method_signature_success(self, mock_skill_modules):
        """Test method signature extraction."""
        with patch('importlib.import_module', side_effect=mock_skill_modules):
            registry = SkillsRegistry()
            
            # Test extracting signature from a mock method
            def test_method(device_name: str, num_days: int = 7):
                """Test method for signature extraction."""
                pass
            
            schema = registry._extract_method_signature("TestSkill", "test_method", test_method)
            
            assert schema is not None
            assert schema["type"] == "function"
            assert schema["function"]["name"] == "TestSkill_test_method"
            assert "device_name" in schema["function"]["parameters"]["properties"]
            assert "num_days" in schema["function"]["parameters"]["properties"]
            assert "device_name" in schema["function"]["parameters"]["required"]
            assert "num_days" not in schema["function"]["parameters"]["required"]  # Has default
    
    def test_get_parameter_schema_device_name(self, mock_skill_modules):
        """Test parameter schema generation for device_name parameters."""
        with patch('importlib.import_module', side_effect=mock_skill_modules):
            registry = SkillsRegistry()
            
            # Test GoveeSkill device_name parameter
            mock_param = Mock()
            mock_param.default = Mock()
            mock_param.default.__class__ = type(Mock._mock_name)  # Mock has no default
            
            schema = registry._get_parameter_schema("device_name", mock_param, "GoveeSkill", "turn_on_device")
            
            assert schema["type"] == "string"
            assert "smart home device" in schema["description"].lower()
    
    def test_get_parameter_schema_num_days(self, mock_skill_modules):
        """Test parameter schema generation for num_days parameters."""
        with patch('importlib.import_module', side_effect=mock_skill_modules):
            registry = SkillsRegistry()
            
            mock_param = Mock()
            mock_param.default = Mock()
            mock_param.default.__class__ = type(Mock._mock_name)
            
            schema = registry._get_parameter_schema("num_days", mock_param, "CalendarSkill", "get_events")
            
            assert schema["type"] == "integer"
            assert schema["minimum"] == 1
            assert schema["maximum"] == 30
    
    def test_execute_function_success(self, mock_skill_modules, mock_skills):
        """Test successful function execution."""
        with patch('importlib.import_module', side_effect=mock_skill_modules):
            registry = SkillsRegistry()
            
            # Test executing a device control function
            result = registry.execute_function("GoveeSkill_turn_on_device", {"device_name": "test lamp"})
            
            assert result["success"] is True
            assert result["message"] == "turn_on_device successful"
            mock_skills["GoveeSkill"].turn_on_device.assert_called_with(device_name="test lamp")
    
    def test_execute_function_failure(self, mock_skill_modules, mock_skills):
        """Test function execution failure."""
        # Make the skill method return False (failure)
        mock_skills["GoveeSkill"].turn_off_device.return_value = False
        
        with patch('importlib.import_module', side_effect=mock_skill_modules):
            registry = SkillsRegistry()
            
            result = registry.execute_function("GoveeSkill_turn_off_device", {"device_name": "test lamp"})
            
            assert result["success"] is False
            assert result["message"] == "turn_off_device failed"
    
    def test_execute_function_invalid_name(self, mock_skill_modules):
        """Test function execution with invalid function name."""
        with patch('importlib.import_module', side_effect=mock_skill_modules):
            registry = SkillsRegistry()
            
            result = registry.execute_function("invalid_function_name", {})
            
            assert result["success"] is False
            assert "Invalid function name format" in result["error"]
    
    def test_execute_function_skill_not_found(self, mock_skill_modules):
        """Test function execution with non-existent skill."""
        with patch('importlib.import_module', side_effect=mock_skill_modules):
            registry = SkillsRegistry()
            
            result = registry.execute_function("NonExistentSkill_method", {})
            
            assert result["success"] is False
            assert "Skill NonExistentSkill not found" in result["error"]
    
    def test_execute_function_method_not_found(self, mock_skill_modules):
        """Test function execution with non-existent method."""
        with patch('importlib.import_module', side_effect=mock_skill_modules):
            registry = SkillsRegistry()
            
            result = registry.execute_function("GoveeSkill_nonexistent_method", {})
            
            assert result["success"] is False
            assert "Method nonexistent_method not found" in result["error"]
    
    def test_execute_function_parameter_error(self, mock_skill_modules, mock_skills):
        """Test function execution with parameter errors."""
        # Make the method raise a TypeError (parameter mismatch)
        mock_skills["GoveeSkill"].turn_on_device.side_effect = TypeError("Missing required parameter")
        
        with patch('importlib.import_module', side_effect=mock_skill_modules):
            registry = SkillsRegistry()
            
            result = registry.execute_function("GoveeSkill_turn_on_device", {})
            
            assert result["success"] is False
            assert "Parameter error" in result["error"]
    
    def test_execute_function_data_return_type(self, mock_skill_modules, mock_skills):
        """Test function execution with data return type."""
        # Make method return data instead of boolean
        mock_skills["CalendarSkill"].get_events_for_n_days.return_value = '{"events": [{"title": "Test Event"}]}'
        
        with patch('importlib.import_module', side_effect=mock_skill_modules):
            registry = SkillsRegistry()
            
            result = registry.execute_function("CalendarSkill_get_events_for_n_days", {"num_days": 7})
            
            assert result["success"] is True
            assert result["message"] == "get_events_for_n_days completed successfully"
            assert result["result"] == '{"events": [{"title": "Test Event"}]}'
    
    def test_execute_function_exception_handling(self, mock_skill_modules, mock_skills):
        """Test function execution with unexpected exceptions."""
        # Make method raise unexpected exception
        mock_skills["GoveeSkill"].turn_on_device.side_effect = Exception("Unexpected error")
        
        with patch('importlib.import_module', side_effect=mock_skill_modules), \
             patch('logging.error') as mock_log_error:
            
            registry = SkillsRegistry()
            
            result = registry.execute_function("GoveeSkill_turn_on_device", {"device_name": "test"})
            
            assert result["success"] is False
            assert "Execution error" in result["error"]
            mock_log_error.assert_called()
    
    def test_govee_skill_method_filtering(self, mock_skill_modules, mock_skills):
        """Test that GoveeSkill specific methods are filtered correctly."""
        # Add specific methods to GoveeSkill
        mock_skills["GoveeSkill"].turn_on_plug = Mock()
        mock_skills["GoveeSkill"].turn_off_plug = Mock()
        mock_skills["GoveeSkill"].turn_on_led_strip = Mock()
        mock_skills["GoveeSkill"].turn_off_led_strip = Mock()
        mock_skills["GoveeSkill"].turn_on_device = Mock()
        mock_skills["GoveeSkill"].turn_off_device = Mock()
        
        with patch('importlib.import_module', side_effect=mock_skill_modules):
            registry = SkillsRegistry()
            
            # Check that generic methods are preferred over specific ones
            govee_function_names = [
                tool["function"]["name"] for tool in registry.function_tools
                if tool["function"]["name"].startswith("GoveeSkill_")
            ]
            
            # Should have generic device methods
            assert "GoveeSkill_turn_on_device" in govee_function_names
            assert "GoveeSkill_turn_off_device" in govee_function_names
            
            # Should not have specific methods if generic ones exist
            assert "GoveeSkill_turn_on_plug" not in govee_function_names
            assert "GoveeSkill_turn_off_plug" not in govee_function_names
    
    def test_generate_method_description_with_device_names(self, mock_skill_modules, mock_skills):
        """Test method description generation includes device names."""
        mock_skills["GoveeSkill"].device_cache = {"test lamp": {}}
        
        with patch('importlib.import_module', side_effect=mock_skill_modules):
            registry = SkillsRegistry()
            
            description = registry._generate_method_description("GoveeSkill", "turn_on_device")
            
            assert "test lamp" in description
            assert "smart home device" in description.lower()
    
    def test_generate_method_description_fallback(self, mock_skill_modules):
        """Test method description generation fallback behavior."""
        with patch('importlib.import_module', side_effect=mock_skill_modules):
            registry = SkillsRegistry()
            
            # Test fallback for unknown method
            description = registry._generate_method_description("TestSkill", "unknown_method")
            
            assert description == "Execute unknown_method from TestSkill"
    
    @pytest.mark.parametrize("skill_name,method_name,expected_in_desc", [
        ("CalendarSkill", "get_events_for_n_days", "calendar events"),
        ("WeatherSkill", "build_weather_input_today", "weather information"),
        ("NewsSkill", "get_news_headlines_voice", "news headlines"),
        ("TuyaSkill", "open_blind", "smart blind"),
        ("GoveeSkill", "get_devices", "smart home devices"),
    ])
    def test_method_descriptions_parametrized(self, mock_skill_modules, skill_name, method_name, expected_in_desc):
        """Parametrized test for method descriptions."""
        with patch('importlib.import_module', side_effect=mock_skill_modules):
            registry = SkillsRegistry()
            
            description = registry._generate_method_description(skill_name, method_name)
            
            assert expected_in_desc.lower() in description.lower()
    
    def test_thread_safety(self, mock_skill_modules):
        """Test that SkillsRegistry operations are thread-safe."""
        import threading
        import time
        
        errors = []
        results = []
        
        def registry_operations():
            try:
                with patch('importlib.import_module', side_effect=mock_skill_modules):
                    registry = SkillsRegistry()
                    result = registry.execute_function("GoveeSkill_get_devices", {"format_type": "developer"})
                    results.append(result)
            except Exception as e:
                errors.append(e)
        
        # Run multiple threads
        threads = []
        for i in range(3):
            thread = threading.Thread(target=registry_operations)
            threads.append(thread)
            thread.start()
        
        for thread in threads:
            thread.join(timeout=5)
        
        assert len(errors) == 0, f"Thread safety errors: {errors}"
        assert len(results) == 3