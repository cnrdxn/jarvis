# Tuya Curtain Skill Fix Summary

## Problem Identified
The Tuya curtain skill was taking ~30 seconds to fail when the curtain device was offline, causing poor user experience.

## Root Cause
1. **Device Offline**: The curtain device at IP 192.168.0.63 is currently unreachable
2. **Long Timeouts**: TinyTuya was using default ~35 second timeouts
3. **No Quick Connectivity Check**: The skill attempted full operations without checking if device was online first

## Fixes Implemented

### 1. Faster Timeout Configuration
- Set socket timeout to **5 seconds** for device connections
- Set socket retry limit to **1** to avoid multiple long retries
- Added **3-second timeout** for quick connectivity checks

### 2. Quick Connectivity Check
- Added `_quick_connectivity_check()` method that tests device reachability in ~3 seconds
- All operations now check connectivity first before attempting commands
- Provides immediate failure when device is offline

### 3. Improved Error Handling
- Clear error messages: "Device is offline or unreachable"
- Proper status responses with `online: false` flag
- Detailed error information in response payloads

### 4. Better Logging
- Added detailed logging for connectivity issues
- Clear distinction between network errors and command failures
- Informative log messages for debugging

## Performance Improvement
- **Before**: 30+ seconds to fail when device offline
- **After**: 3-5 seconds to fail when device offline
- **Some operations**: Sub-second response when connectivity cache is hit

## Current Device Status
**Device**: 窗帘电动轨道 (Electric Curtain Track)
- **ID**: ebe5f48ccf4a5fd1dcpjni  
- **Configured IP**: 192.168.0.63
- **Status**: OFFLINE/UNREACHABLE
- **Category**: cl (curtain/blind)
- **Model**: BCM700D

## Troubleshooting Steps for Device Connectivity

### Immediate Steps
1. **Check device power** - Ensure curtain motor is plugged in and powered on
2. **Check WiFi connection** - Device may have disconnected from WiFi
3. **Power cycle device** - Unplug and reconnect power to the curtain motor

### Network Diagnostics
1. **Check router admin panel** - Look for device 192.168.0.63 in connected devices
2. **IP address change** - Device may have gotten a new IP from DHCP
3. **Network isolation** - Check if device is on guest network or isolated VLAN

### Device Rediscovery
```bash
# Run device discovery to find current IP
python3 claude-tests/rediscover_tuya_devices.py

# Or use TinyTuya wizard directly
python3 -m tinytuya wizard
```

### If Device is Found at New IP
1. Update `artifacts/devices.json` with new IP address
2. Restart the brain server to reload device configuration
3. Test functionality with the improved skill

### If Device Cannot Be Found
1. Check Tuya Smart app - verify device is online there
2. Re-pair device with Tuya Smart app if necessary
3. Extract new device credentials using TinyTuya wizard
4. Update configuration files with new credentials

## Testing Commands
```bash
# Test current skill performance (should be fast now)
python3 claude-tests/test_improved_tuya_skill.py

# Test network connectivity
python3 claude-tests/test_network_connectivity.py

# Rediscover devices
python3 claude-tests/rediscover_tuya_devices.py

# Debug specific issues
python3 claude-tests/debug_tuya_curtain.py
```

## Files Modified
- `skills/TuyaSkill.py` - Added timeout handling and quick connectivity checks
- `claude-tests/` - Added comprehensive debugging and testing scripts

## Next Steps
1. **Resolve device connectivity** - Follow troubleshooting steps above
2. **Test with online device** - Once device is back online, test curtain control
3. **Monitor performance** - Verify 3-5 second response times are maintained
4. **Update documentation** - Add device maintenance procedures to avoid future issues