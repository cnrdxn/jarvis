# Jarvis Home Assistant - Comprehensive Test Suite

## 🎯 Overview

This directory contains a comprehensive, security-conscious integration test suite for the Jarvis Home Assistant system. The test suite covers all components of the system including core classes, ecosystem components, skills, and end-to-end WebSocket communication.

## 🏗️ Test Architecture

### Core Principles
- **Security First**: All tests use mock data with no real API keys or sensitive information
- **Complete Isolation**: Tests run in isolated environments with temporary databases and files
- **Comprehensive Coverage**: Tests cover unit, integration, and end-to-end scenarios
- **External API Mocking**: All external services (OpenAI, ElevenLabs, etc.) are comprehensively mocked

### Test Structure

```
tests/
├── conftest.py                     # Pytest configuration and fixtures
├── test_classes_config.py          # Config class unit tests
├── test_classes_memory.py          # Memory system unit tests
├── test_classes_models_openai.py   # OpenAI integration unit tests
├── test_classes_skills_registry.py # Skills registry unit tests
├── test_skills_integration.py      # All skills integration tests
├── test_ecosystem_integration.py   # WebSocket and ecosystem tests
├── test_memory_integration.py      # Memory system integration tests
├── test_security_compliance.py     # Security compliance tests
├── run_tests.py                    # Comprehensive test runner
└── README.md                       # This file
```

## 🔒 Security Features

### API Key Protection
- All API keys are mocked with clearly identifiable test values
- Real API key patterns are detected and blocked
- No production credentials ever used in tests

### Port Isolation
- Test ports (8002-8005) are different from production (8001)
- Automatic validation prevents port conflicts

### Data Isolation
- Temporary databases and files used exclusively
- No modification of production data or configuration
- Complete cleanup after test runs

### Network Isolation
- All external API calls are comprehensively mocked
- No real network requests made during testing
- WebSocket communication tested locally only

## 🧪 Test Categories

### 1. Unit Tests
**Core Classes Testing**
- `test_classes_config.py` - Configuration management
- `test_classes_memory.py` - ChromaDB vector memory system
- `test_classes_models_openai.py` - OpenAI conversation models
- `test_classes_skills_registry.py` - Dynamic skill loading

**Coverage:**
- Configuration loading and key retrieval
- Memory storage, retrieval, and similarity search
- OpenAI function calling and streaming responses
- Skills registry dynamic loading and execution

### 2. Integration Tests
**Skills Integration**
- `test_skills_integration.py` - All skill classes with mocked APIs

**Ecosystem Integration**
- `test_ecosystem_integration.py` - WebSocket communication and clients

**Memory Integration**
- `test_memory_integration.py` - Complete memory system workflows

**Coverage:**
- Calendar integration (CalDAV mocked)
- Weather API integration (Open-Meteo mocked)
- Smart home control (Govee and Tuya APIs mocked)
- News aggregation (NewsAPI mocked)
- WebSocket client-server communication
- Conversation memory context retrieval

### 3. Security Compliance Tests
**Security Validation**
- `test_security_compliance.py` - Comprehensive security checks

**Coverage:**
- API key exposure detection
- Production data leakage prevention
- Temporary file security
- Network isolation verification
- Configuration sanitization

## 🚀 Running Tests

### Quick Start
```bash
# Run all tests
python tests/run_tests.py

# Run specific test categories
python tests/run_tests.py unit
python tests/run_tests.py integration
python tests/run_tests.py security

# Validate environment only
python tests/run_tests.py validate
```

### Using Pytest Directly
```bash
# Run all tests with verbose output
pytest tests/ -v

# Run specific test file
pytest tests/test_classes_memory.py -v

# Run with coverage (if pytest-cov installed)
pytest tests/ --cov=classes --cov=ecosystem --cov=skills
```

### Environment Setup
```bash
# Install test dependencies
pip install pytest pytest-asyncio websockets

# Ensure you're in the project root
cd /path/to/house-butler
```

## 🎛️ Test Configuration

### Fixtures (conftest.py)
The test suite uses comprehensive fixtures for isolation:

- `mock_config` - Test configuration with safe API keys
- `test_memory_db` - Isolated ChromaDB instance
- `mock_openai` - Complete OpenAI API mocking
- `mock_elevenlabs` - ElevenLabs TTS mocking
- `mock_requests` - HTTP requests mocking
- `mock_caldav` - Calendar integration mocking
- `mock_tinytuya` - Smart home device mocking
- `isolated_test_environment` - Complete environment isolation

### Test Data
All test data is clearly marked and contains no real information:
- API keys contain "test" or "mock" identifiers
- Email addresses use example.com domain
- Device names are clearly test devices
- All ports are in test ranges (8002-8005)

## 📊 Test Coverage

### Core Classes Coverage
- ✅ Config: Key retrieval, bucket isolation, thread safety
- ✅ Memory: CRUD operations, similarity search, ChromaDB integration
- ✅ ModelsOpenAI: Function calling, streaming, conversation flow
- ✅ SkillsRegistry: Dynamic loading, schema generation, execution

### Skills Coverage
- ✅ CalendarSkill: Event retrieval, prompt building, CalDAV integration
- ✅ WeatherSkill: Weather data fetching, prompt formatting
- ✅ GoveeSkill: Device control, API communication, error handling
- ✅ NewsSkill: Headline retrieval, filtering, voice/display formatting
- ✅ TuyaSkill: Blind control, device management, local communication

### Ecosystem Coverage
- ✅ Brain Server: WebSocket handling, conversation management, memory clearing
- ✅ Manual Input Client: Text-based interaction, protocol compliance
- ✅ Telegram Client: User authorization, rate limiting, brain communication
- ✅ Visual Client: Audio monitoring, rendering system initialization

### Integration Coverage
- ✅ End-to-end WebSocket communication
- ✅ Memory system with conversation context
- ✅ Skills execution with function calling
- ✅ Multi-client concurrent connections
- ✅ Error handling and recovery

## 🛠️ Extending Tests

### Adding New Test Files
1. Create file following naming convention: `test_[component]_[type].py`
2. Import necessary fixtures from `conftest.py`
3. Use security-conscious test data (no real API keys/credentials)
4. Add comprehensive mocking for external services

### Adding New Fixtures
1. Add to `conftest.py` following existing patterns
2. Ensure complete isolation from production
3. Use temporary directories/databases
4. Include proper cleanup

### Security Guidelines
- Never use real API keys or credentials
- Always use test ports (8002+) 
- Mock all external service calls
- Use temporary files/databases
- Include "test" markers in all test data

## 🐛 Troubleshooting

### Common Issues

**Import Errors**
```bash
# Ensure Python path includes project root
export PYTHONPATH=/path/to/house-butler:$PYTHONPATH
```

**WebSocket Connection Errors**
```bash
# Check if test ports are available
netstat -ln | grep 800[2-5]
```

**Mock Issues**
```python
# Verify mocks are active in test
def test_example(mock_requests):
    assert mock_requests is not None
```

**Async Test Issues**
```python
# Use pytest-asyncio for async tests
@pytest.mark.asyncio
async def test_async_function():
    # async test code
```

### Debug Mode
```bash
# Run with debug output
pytest tests/ -v -s --tb=long

# Run single test with maximum verbosity
pytest tests/test_memory_integration.py::TestMemorySystemIntegration::test_memory_conversation_flow_integration -vvs
```

## 📈 Test Metrics

The test runner provides comprehensive metrics:
- Total tests run
- Pass/fail counts
- Security compliance status
- Execution time
- Detailed error reports

Reports are saved to `tests/test_report.json` after each run.

## 🤝 Contributing

When adding new functionality to the Jarvis system:

1. **Add corresponding tests** in appropriate test files
2. **Update mocks** if new external services are used
3. **Verify security compliance** with no real credentials
4. **Run full test suite** before submitting changes
5. **Update this README** if test architecture changes

## 📋 Test Checklist

Before deployment, ensure:
- [ ] All tests pass (`python tests/run_tests.py`)
- [ ] No security violations detected
- [ ] New features have corresponding tests
- [ ] External APIs are properly mocked
- [ ] No real credentials in test code
- [ ] Test data is clearly marked as test data

## 🔍 Test Philosophy

This test suite follows these principles:

1. **Security by Design**: Every test is designed with security in mind
2. **Complete Isolation**: Tests never affect production systems
3. **Comprehensive Coverage**: All critical paths are tested
4. **Realistic Scenarios**: Tests simulate real-world usage patterns
5. **Maintainable Code**: Tests are well-documented and easy to extend

The goal is to provide confidence that the Jarvis Home Assistant system works correctly while maintaining the highest security standards.

---

**⚡ Quick Commands:**
```bash
# Full test suite
python tests/run_tests.py

# Security check only
python tests/run_tests.py security

# Unit tests only
python tests/run_tests.py unit
```