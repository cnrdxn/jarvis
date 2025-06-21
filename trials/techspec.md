# Govee Smart Device Controller - Technical Specification

## Overview
This specification defines a Python class for controlling Govee smart devices (plugs and LED strips) via the Govee OpenAPI. The class will provide methods to discover devices and control their power state using human-readable names set in the Govee app.

## API Configuration
- **Base URL**: `https://openapi.api.govee.com`
- **Authentication**: API Key passed in `Govee-API-Key` header
- **Rate Limit**: 10,000 requests per account per day
- **Content-Type**: `application/json`

## Class: `GoveeController`

### Constructor
```python
def __init__(self, api_key: str)
```
- **Parameters**: 
  - `api_key`: Govee API key for authentication
- **Purpose**: Initialize the controller with API credentials and set up HTTP session

### Method: `get_devices(format_type: str = "developer") -> dict`
Query all available Govee devices and return device information in specified format.

**Parameters:**
- `format_type`: Either "developer" or "jarvis"
  - "developer": Returns complete device information for debugging/development
  - "jarvis": Returns simplified format with only human-readable names for AI assistant

**API Endpoint:** `GET /router/api/v1/user/devices`

**Headers:**
- `Govee-API-Key`: {api_key}
- `Content-Type`: application/json

**Return Format - Developer:**
```json
{
  "devices": [
    {
      "sku": "H6159",
      "device": "AA:BB:CC:DD:EE:FF:GG:HH",
      "device_name": "Living Room Lamp",
      "device_type": "plug|led_strip",
      "capabilities": [...],
      "online": true
    }
  ],
  "total_count": 5
}
```

**Return Format - Jarvis:**
```json
{
  "plugs": [
    "Living Room Lamp",
    "Kitchen Coffee Maker"
  ],
  "led_strips": [
    "Bedroom Strip Light",
    "TV Backlight"
  ]
}
```

**Implementation Notes:**
- Parse the raw API response to extract device names from the `deviceName` field
- Categorize devices by type (determine from `sku` or `capabilities`)
- Filter out offline devices
- Handle API errors gracefully with appropriate error messages

### Method: `turn_on_plug(device_name: str) -> bool`
Turn on a smart plug by its human-readable name.

**Parameters:**
- `device_name`: Human-readable name as set in Govee app

**API Endpoint:** `POST /router/api/v1/device/control`

**Headers:**
- `Govee-API-Key`: {api_key}
- `Content-Type`: application/json

**Request Payload:**
```json
{
  "requestId": "uuid-generated-string",
  "payload": {
    "sku": "device_model_from_cache",
    "device": "device_mac_from_cache", 
    "capability": {
      "type": "devices.capabilities.on_off",
      "instance": "powerSwitch",
      "value": 1
    }
  }
}
```

**Return Value:** `True` if successful, `False` if failed
**Error Handling:** Log specific error messages for device not found, offline, or API errors

### Method: `turn_off_plug(device_name: str) -> bool`
Turn off a smart plug by its human-readable name.

**Implementation:** Identical to `turn_on_plug` except `value: 0` in capability payload.

### Method: `turn_on_led_strip(device_name: str) -> bool`
Turn on an LED strip by its human-readable name.

**Implementation:** Same as plug control but verify device type is LED strip before sending command.

### Method: `turn_off_led_strip(device_name: str) -> bool`
Turn off an LED strip by its human-readable name.

**Implementation:** Same as plug control but verify device type is LED strip and use `value: 0`.

## Internal Helper Methods

### Method: `_refresh_device_cache() -> None`
- Call `get_devices("developer")` and cache device information
- Create mapping of human-readable names to device SKU and MAC address
- Should be called on initialization and periodically

### Method: `_find_device_by_name(device_name: str) -> dict | None`
- Search cached devices for matching human-readable name
- Return device info (sku, device MAC, type) or None if not found
- Case-insensitive matching

### Method: `_generate_request_id() -> str`
- Generate unique UUID for each API request
- Use Python's `uuid.uuid4()` function

### Method: `_send_control_command(sku: str, device: str, value: int) -> bool`
- Generic method to send on/off commands
- Handle HTTP errors and API rate limiting
- Return success/failure status

## Error Handling Requirements

1. **API Rate Limiting**: Detect 429 responses and provide helpful error message
2. **Device Not Found**: Clear error when requested device name doesn't exist
3. **Device Offline**: Detect and report when device is offline
4. **Network Errors**: Handle connection timeouts and network failures
5. **Invalid API Key**: Detect 401 responses and guide user to check credentials

## Dependencies
- `requests`: For HTTP API calls
- `uuid`: For generating request IDs
- `json`: For payload serialization
- `logging`: For error logging and debugging

## Usage Example
```python
# Initialize controller
govee = GoveeController(api_key="your_api_key_here")

# Get all devices for Jarvis
jarvis_devices = govee.get_devices("jarvis")
print(jarvis_devices["plugs"])

# Control devices
success = govee.turn_on_plug("Living Room Lamp")
if success:
    print("Lamp turned on successfully")

success = govee.turn_off_led_strip("TV Backlight")
if success:
    print("LED strip turned off successfully")
```

## Configuration Requirements
- API key is stored in the conf file, fetch it as it's fetched in all other classes/implementations
- Device cache should refresh automatically every 5 minutes or on first failure
- All API calls should have 10-second timeout
- Implement exponential backoff for rate limit handling
