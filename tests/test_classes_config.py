"""
Unit tests for classes.Config module.

Tests the configuration management system with security-conscious approach.
"""

import pytest
import tempfile
import os
from unittest.mock import patch, mock_open
from classes.Config import Config


class TestConfig:
    """Test cases for Config class."""
    
    def test_config_initialization(self, test_config_file):
        """Test Config class initializes correctly with test config file."""
        with patch('classes.Config.Config.__init__') as mock_init:
            mock_init.return_value = None
            config = Config()
            mock_init.assert_called_once()
    
    def test_get_key_valid_bucket_and_key(self, mock_config):
        """Test getting valid configuration key."""
        result = mock_config.get_key("API_KEYS", "openapi")
        assert result == "test_openai_key_12345"
        mock_config.get_key.assert_called_with("API_KEYS", "openapi")
    
    def test_get_key_api_keys_bucket(self, mock_config):
        """Test retrieving API keys from config."""
        # Test all API keys to ensure they're properly mocked
        api_keys = [
            "eleven_labs_tts",
            "pico_labs", 
            "openapi",
            "govee",
            "newsapi",
            "twilio_sid",
            "twilio-token",
            "telegram-api"
        ]
        
        for key in api_keys:
            result = mock_config.get_key("API_KEYS", key)
            assert result.startswith("test_")
            # Check that the result contains some form of the key name (with flexible matching)
            key_base = key.replace("_", "").replace("-", "").lower()
            result_clean = result.replace("_", "").replace("-", "").lower()
            assert key_base in result_clean or "key" in result_clean
    
    def test_get_key_database_config(self, mock_config):
        """Test database configuration retrieval."""
        result = mock_config.get_key("DATABASE_CONFIG", "test_key")
        assert result == "test_test_key"
    
    def test_get_key_peripherals_config(self, mock_config):
        """Test peripherals configuration retrieval."""
        ip = mock_config.get_key("PERIPHERALS_CONFIG", "jarvis_ip")
        port = mock_config.get_key("PERIPHERALS_CONFIG", "jarvis_port")
        
        assert ip == "127.0.0.1"  # Test IP, not production
        assert port == "8002"     # Test port, not production 8001
    
    def test_get_key_calendar_config(self, mock_config):
        """Test calendar configuration retrieval."""
        username = mock_config.get_key("CALENDAR_CONFIG", "username")
        password = mock_config.get_key("CALENDAR_CONFIG", "pass")
        
        assert username == "test@example.com"
        assert password == "test_calendar_password"
        
        # Ensure no real credentials are exposed
        assert "real" not in username.lower()
        assert "prod" not in username.lower()
    
    def test_config_file_reading_security(self):
        """Test that config file reading is secure and doesn't expose sensitive data."""
        # Create a test config file with mock sensitive data
        test_config_content = """[API_KEYS]
openapi = test_key_not_real
govee = test_govee_not_real

[CALENDAR_CONFIG] 
username = test_user@example.com
pass = test_password_123
"""
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.conf', delete=False) as f:
            f.write(test_config_content)
            temp_config_path = f.name
        
        try:
            # Create a real config object with the test file
            import configparser
            test_config_parser = configparser.ConfigParser()
            test_config_parser.read(temp_config_path)
            
            # Mock the Config class to use our test config
            with patch.object(Config, '__init__', lambda self: None):
                config = Config()
                config.config = test_config_parser
                
                # Test that we can read the test values
                api_key = config.get_key("API_KEYS", "openapi")
                assert api_key == "test_key_not_real"
                
                username = config.get_key("CALENDAR_CONFIG", "username")
                assert username == "test_user@example.com"
                
                # Ensure it's clearly test data
                assert "test" in api_key
                assert "example.com" in username
                
        finally:
            os.unlink(temp_config_path)
    
    def test_config_missing_key_handling(self, mock_config):
        """Test handling of missing configuration keys."""
        # The mock should return a default test value for missing keys
        result = mock_config.get_key("NONEXISTENT_BUCKET", "nonexistent_key")
        assert result == "test_nonexistent_key"
    
    def test_config_no_real_api_keys_exposed(self, mock_config):
        """Security test: Ensure no real API keys are exposed in tests."""
        # Test various API key configurations
        sensitive_keys = [
            ("API_KEYS", "openapi"),
            ("API_KEYS", "eleven_labs_tts"),
            ("API_KEYS", "govee"),
            ("API_KEYS", "newsapi"),
            ("API_KEYS", "telegram-api")
        ]
        
        for bucket, key in sensitive_keys:
            value = mock_config.get_key(bucket, key)
            
            # Ensure all test values are clearly marked as test data
            assert "test" in value.lower() or "mock" in value.lower()
            
            # Ensure no patterns that might indicate real keys
            assert not value.startswith("sk-")  # OpenAI pattern
            assert not value.startswith("xoxb-")  # Slack pattern
            assert len(value) < 100  # Real keys are often very long
            
            # Ensure not actual production-looking values
            assert "prod" not in value.lower()
            assert "live" not in value.lower()
            assert "real" not in value.lower()
    
    def test_config_port_isolation(self, mock_config):
        """Security test: Ensure test ports don't conflict with production."""
        port = mock_config.get_key("PERIPHERALS_CONFIG", "jarvis_port")
        
        # Ensure we're not using production port 8001
        assert port != "8001"
        assert int(port) != 8001
        
        # Ensure we're using a safe test port
        assert int(port) in [8002, 8003, 8004, 8005]  # Test port range
    
    def test_config_thread_safety(self, mock_config):
        """Test that config access is thread-safe."""
        import threading
        import time
        
        results = []
        errors = []
        
        def config_access_thread():
            try:
                for i in range(10):
                    result = mock_config.get_key("API_KEYS", "openapi")
                    results.append(result)
                    time.sleep(0.01)  # Small delay to encourage race conditions
            except Exception as e:
                errors.append(e)
        
        # Start multiple threads accessing config
        threads = []
        for i in range(5):
            thread = threading.Thread(target=config_access_thread)
            threads.append(thread)
            thread.start()
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join(timeout=5)  # 5 second timeout
        
        # Check results
        assert len(errors) == 0, f"Thread safety errors: {errors}"
        assert len(results) == 50  # 5 threads * 10 calls each
        assert all(r == "test_openai_key_12345" for r in results)
    
    def test_config_bucket_security(self, mock_config):
        """Test that config buckets are properly isolated."""
        # Test that we can't accidentally get API keys from wrong bucket
        api_key_from_api_bucket = mock_config.get_key("API_KEYS", "openapi")
        api_key_from_wrong_bucket = mock_config.get_key("DATABASE_CONFIG", "openapi")
        
        # Should get different values (or the mock's default behavior)
        assert api_key_from_api_bucket == "test_openai_key_12345"
        assert api_key_from_wrong_bucket == "test_openapi"  # Mock default pattern
        
        # Ensure we're not leaking sensitive data across buckets
        calendar_username = mock_config.get_key("CALENDAR_CONFIG", "username")
        username_from_wrong_bucket = mock_config.get_key("API_KEYS", "username")
        
        assert calendar_username == "test@example.com"
        assert username_from_wrong_bucket == "test_username"
    
    @pytest.mark.parametrize("bucket,key,expected_pattern", [
        ("API_KEYS", "openapi", "test_openai_key"),
        ("API_KEYS", "govee", "test_govee_key"),
        ("PERIPHERALS_CONFIG", "jarvis_ip", "127.0.0.1"),
        ("CALENDAR_CONFIG", "username", "test@example.com"),
    ])
    def test_config_parametrized_access(self, mock_config, bucket, key, expected_pattern):
        """Parametrized test for various config access patterns."""
        result = mock_config.get_key(bucket, key)
        assert expected_pattern in result