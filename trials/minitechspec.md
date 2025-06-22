# GoveeSkill Usage Guide

## Overview
The `GoveeSkill` class provides control over Govee smart home devices including plugs and LED strips through the Govee API.

## Setup
```python
from skills.GoveeSkill import GoveeSkill

# Initialize (requires Govee API key in config)
govee = GoveeSkill()
```

## Methods

### Device Discovery
```python
# Get all devices in developer format
devices = govee.get_devices("developer")

# Get devices formatted for Jarvis
devices = govee.get_devices("jarvis")
```

### Plug Control
```python
# Turn plug on/off by name
govee.turn_on_plug("bedroom lamp")
govee.turn_off_plug("bedroom lamp")
```

### LED Strip Control
```python
# Turn LED strip on/off by name
govee.turn_on_led_strip("kitchen lights")
govee.turn_off_led_strip("kitchen lights")
```

## Features
- Automatic device caching (5-minute refresh)
- Fuzzy device name matching
- Error handling and logging
- Rate limit protection
- Device type detection (plug/LED strip)

## Requirements
- Govee API key configured in `Config` under `API_KEYS.govee`
- Network connectivity to Govee API endpoints