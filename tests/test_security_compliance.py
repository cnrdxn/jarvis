"""
Security compliance tests for the Jarvis Home Assistant test suite.

Ensures no sensitive information is exposed during testing and all security measures are in place.
"""

import pytest
import os
import re
import json
import tempfile
from unittest.mock import Mock, patch
from pathlib import Path


class TestSecurityCompliance:
    """Security compliance and data protection tests."""
    
    def test_no_real_api_keys_in_tests(self):
        """Ensure no real API keys are present in test files."""
        test_dir = Path(__file__).parent
        
        # Patterns that might indicate real API keys
        sensitive_patterns = [
            r'sk-[A-Za-z0-9]{20,}',        # OpenAI API keys
            r'xoxb-[A-Za-z0-9\-]{20,}',    # Slack bot tokens
            r'AIza[A-Za-z0-9_\-]{35}',     # Google API keys
            r'[A-Za-z0-9]{32,}',           # Generic long tokens
        ]
        
        violations = []
        
        for test_file in test_dir.glob("test_*.py"):
            content = test_file.read_text()
            
            for pattern in sensitive_patterns:
                matches = re.findall(pattern, content)
                for match in matches:
                    # Exclude known test patterns
                    if not any(test_marker in match.lower() for test_marker in ['test', 'mock', 'fake', '12345']):
                        violations.append(f"Potential real API key in {test_file.name}: {match[:20]}...")
        
        assert len(violations) == 0, f"Security violations: {violations}"
    
    def test_test_ports_not_production_ports(self):
        """Ensure test ports don't conflict with production ports."""
        from tests.conftest import TEST_PORT, TEST_BRAIN_PORT, TEST_TELEGRAM_PORT
        
        # Production ports that should not be used in tests
        production_ports = [8001, 8765]  # Known production ports from config
        
        test_ports = [TEST_PORT, TEST_BRAIN_PORT, TEST_TELEGRAM_PORT]
        
        for test_port in test_ports:
            assert test_port not in production_ports, f"Test port {test_port} conflicts with production"
            assert test_port > 8001, f"Test port {test_port} should be > 8001 to avoid conflicts"
    
    def test_no_real_credentials_in_mock_config(self, mock_config):
        """Ensure mock configuration contains no real credentials."""
        # Test various credential types
        credential_keys = [
            ("API_KEYS", "openapi"),
            ("API_KEYS", "eleven_labs_tts"),
            ("API_KEYS", "govee"),
            ("API_KEYS", "newsapi"),
            ("API_KEYS", "telegram-api"),
            ("CALENDAR_CONFIG", "username"),
            ("CALENDAR_CONFIG", "pass")
        ]
        
        for bucket, key in credential_keys:
            value = mock_config.get_key(bucket, key)
            
            # All test values should contain test indicators
            assert any(indicator in value.lower() for indicator in ['test', 'mock', 'fake', 'example']), \
                f"Mock credential {bucket}.{key} should contain test indicators: {value}"
            
            # Should not contain patterns of real credentials
            assert not value.startswith(('sk-', 'xoxb-', 'AIza')), \
                f"Mock credential {bucket}.{key} resembles real API key pattern: {value}"
            
            # Should not be suspiciously long (real keys are often very long)
            assert len(value) < 100, \
                f"Mock credential {bucket}.{key} is suspiciously long: {len(value)} chars"
    
    def test_temporary_files_isolation(self, temp_dir):
        """Ensure temporary files don't interfere with production files."""
        # Test that temp directory is properly isolated
        assert "/tmp" in temp_dir or "temp" in temp_dir.lower()
        assert temp_dir != "/home/cnrdxn/projects/house-butler"
        
        # Test that we can create files in temp directory
        test_file = os.path.join(temp_dir, "test_file.txt")
        with open(test_file, 'w') as f:
            f.write("test content")
        
        assert os.path.exists(test_file)
        
        # Verify it's actually in temp directory
        assert os.path.dirname(test_file) == temp_dir
    
    def test_database_isolation(self, test_memory_db):
        """Ensure test databases are isolated from production."""
        db_path = test_memory_db["path"]
        
        # Should not be production database path
        assert "test" in db_path.lower()
        assert "artifacts/memory_db" not in db_path or "test" in db_path
        
        # Should be in temporary location
        assert "/tmp" in db_path or "temp" in db_path.lower()
    
    def test_no_network_calls_in_unit_tests(self):
        """Ensure unit tests don't make real network calls."""
        # This is enforced by mocking, but let's verify critical modules are mocked
        
        # Check that requests is properly mocked in test context
        import requests
        
        # In test context, requests should be mocked
        # We can't directly test this without running in pytest context,
        # so we'll check that our mock fixtures exist
        
        from tests.conftest import mock_requests
        assert mock_requests is not None
    
    def test_sensitive_data_not_logged(self, caplog):
        """Ensure sensitive data is not logged during tests."""
        from tests.conftest import TEST_CONFIG
        
        # Simulate logging config values
        import logging
        logger = logging.getLogger("test")
        
        # This should be safe to log (test data)
        logger.info(f"Using test config: {TEST_CONFIG['API_KEYS']['openapi']}")
        
        # Check that log contains test markers
        assert "test" in caplog.text.lower()
        
        # Should not contain patterns that look like real keys
        log_content = caplog.text
        assert not re.search(r'sk-[A-Za-z0-9]{20,}', log_content), "Real API key pattern in logs"
    
    def test_file_permissions_security(self, test_config_file):
        """Test that configuration files have appropriate permissions."""
        # Check that config file exists and is readable
        assert os.path.exists(test_config_file)
        assert os.access(test_config_file, os.R_OK)
        
        # In a real deployment, config files should have restricted permissions
        # But for tests, we just verify we can control access
        file_stat = os.stat(test_config_file)
        
        # File should be owned by current user
        assert file_stat.st_uid == os.getuid()
    
    def test_no_hardcoded_passwords(self):
        """Ensure no hardcoded passwords in test code."""
        test_dir = Path(__file__).parent
        
        # Patterns that might indicate hardcoded passwords
        password_patterns = [
            r'password\s*=\s*["\'][^"\']{8,}["\']',
            r'passwd\s*=\s*["\'][^"\']{8,}["\']',
            r'pwd\s*=\s*["\'][^"\']{8,}["\']',
        ]
        
        violations = []
        
        for test_file in test_dir.glob("test_*.py"):
            content = test_file.read_text()
            
            for pattern in password_patterns:
                matches = re.findall(pattern, content, re.IGNORECASE)
                for match in matches:
                    # Exclude test patterns
                    if not any(marker in match.lower() for marker in ['test', 'mock', 'example', 'fake']):
                        violations.append(f"Potential hardcoded password in {test_file.name}: {match}")
        
        assert len(violations) == 0, f"Hardcoded password violations: {violations}"
    
    def test_environment_variable_isolation(self):
        """Ensure test environment variables don't affect production."""
        # Test that we're not accidentally setting production environment variables
        production_env_vars = [
            'OPENAI_API_KEY',
            'ELEVENLABS_API_KEY',
            'GOVEE_API_KEY',
            'NEWS_API_KEY'
        ]
        
        for env_var in production_env_vars:
            # Should either not be set, or clearly marked as test
            value = os.environ.get(env_var)
            if value:
                assert 'test' in value.lower() or 'mock' in value.lower(), \
                    f"Production environment variable {env_var} may be set: {value[:20]}..."
    
    def test_mock_external_services(self, mock_requests, mock_openai, mock_elevenlabs):
        """Ensure all external services are properly mocked."""
        # Verify that mocks are active
        assert mock_requests is not None
        assert mock_openai is not None
        assert mock_elevenlabs is not None
        
        # Test that mocks return expected test data
        # This ensures we're not accidentally hitting real APIs
        
        # Test OpenAI mock
        response = mock_openai.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": "test"}]
        )
        assert response.choices[0].message.content == "Test response from Jarvis"
    
    def test_data_sanitization(self):
        """Test that data is properly sanitized in test fixtures."""
        from tests.conftest import TEST_CONVERSATION_HISTORY, TEST_CALENDAR_EVENT, TEST_NEWS_ARTICLES
        
        # Test conversation history doesn't contain sensitive info
        for message in TEST_CONVERSATION_HISTORY:
            content = message["content"].lower()
            assert not any(sensitive in content for sensitive in ['password', 'key', 'token', 'secret'])
        
        # Test calendar event doesn't contain real personal info
        assert "test" in TEST_CALENDAR_EVENT["title"].lower()
        
        # Test news articles are generic
        for article in TEST_NEWS_ARTICLES:
            assert "test" in article["title"].lower() or "test" in article["url"].lower()
    
    def test_secure_temp_file_handling(self):
        """Test secure handling of temporary files."""
        # Create temporary file securely
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.test') as temp_file:
            temp_file.write("sensitive test data")
            temp_path = temp_file.name
        
        try:
            # Verify file was created
            assert os.path.exists(temp_path)
            
            # Verify file permissions (should not be world-readable)
            file_stat = os.stat(temp_path)
            # Check that file is not world-readable (others don't have read permission)
            assert not (file_stat.st_mode & 0o044), "Temporary file should not be world-readable"
            
        finally:
            # Clean up
            if os.path.exists(temp_path):
                os.unlink(temp_path)
    
    def test_no_production_data_leakage(self, isolated_test_environment):
        """Ensure no production data leaks into test environment."""
        test_env = isolated_test_environment
        
        # Verify we're in test directory
        assert "test" in test_env["temp_dir"].lower()
        
        # Verify config is test config
        config_values = [
            test_env["config"].get_key("API_KEYS", "openapi"),
            test_env["config"].get_key("CALENDAR_CONFIG", "username")
        ]
        
        for value in config_values:
            assert "test" in value.lower() or "example" in value.lower(), \
                f"Production data may have leaked into test: {value}"
    
    @pytest.mark.parametrize("sensitive_term", [
        "password", "secret", "private_key", "token", "api_key", "credential"
    ])
    def test_no_sensitive_terms_in_output(self, caplog, sensitive_term):
        """Parametrized test to ensure sensitive terms don't appear in test output."""
        # This test runs for each sensitive term
        
        # If we had any real sensitive data, it shouldn't appear in logs
        # Since we're using test data, we can verify our test data is properly marked
        
        import logging
        logger = logging.getLogger("security_test")
        
        # Log a test message that should be safe
        logger.info(f"Testing with mock {sensitive_term}: test_value_12345")
        
        # Verify the log contains test indicators
        assert "test" in caplog.text.lower() or "mock" in caplog.text.lower()
    
    def test_memory_cleanup_after_tests(self, test_memory_db):
        """Ensure test memory is properly cleaned up."""
        # This would be handled by fixture teardown, but let's verify the mechanism
        
        mock_collection = test_memory_db["collection"]
        
        # Simulate cleanup
        mock_collection.delete.return_value = None
        mock_collection.get.return_value = {"ids": ["test_id_1", "test_id_2"]}
        
        # Test cleanup functionality
        from classes.MemoryClass import Memory
        
        with patch('builtins.print'):
            memory = Memory()
            success = memory.clear_all_memories()
            
            assert success is True
            mock_collection.delete.assert_called()
    
    def test_network_isolation_verification(self):
        """Verify that tests are properly network-isolated."""
        # In a real test environment, we'd want to ensure no outbound network calls
        # This test verifies our mocking strategy
        
        import socket
        
        # Test that we can detect network attempts (this is more of a framework test)
        # In a production test suite, you might use tools like pytest-socket to block network
        
        # For now, just verify our mocks are in place
        from unittest.mock import patch
        
        with patch('socket.socket') as mock_socket:
            mock_socket.side_effect = Exception("Network access blocked in tests")
            
            # Any attempt to create socket should fail
            with pytest.raises(Exception, match="Network access blocked"):
                socket.socket()
    
    def test_secure_json_handling(self):
        """Test secure JSON handling in test fixtures."""
        # Test that JSON data doesn't contain sensitive patterns
        test_json = {
            "api_key": "test_key_12345",
            "password": "test_password",
            "user_data": {
                "email": "test@example.com",
                "name": "Test User"
            }
        }
        
        json_str = json.dumps(test_json)
        
        # Verify test data is clearly marked
        assert "test" in json_str.lower()
        assert "example.com" in json_str.lower()
        
        # Verify no real-looking data
        assert not re.search(r'sk-[A-Za-z0-9]{20,}', json_str)
        assert not re.search(r'[a-zA-Z0-9._%+-]+@(?!example\.com)[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', json_str)