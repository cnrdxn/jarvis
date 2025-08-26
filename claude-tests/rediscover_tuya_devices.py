#!/usr/bin/env python3
"""
Rediscover Tuya devices to find current IP addresses
"""

import tinytuya
import json
import os

def scan_for_devices():
    """Scan network for Tuya devices"""
    print("=== Scanning network for Tuya devices ===")
    print("This may take 30-60 seconds...")
    
    try:
        # Use the newer API without the debug parameter
        devices = tinytuya.deviceScan(maxretry=5)
        print(f"\nFound {len(devices)} devices:")
        
        for i, device in enumerate(devices, 1):
            print(f"\nDevice {i}:")
            for key, value in device.items():
                print(f"  {key}: {value}")
        
        return devices
    except Exception as e:
        print(f"Device scan failed: {e}")
        return []

def compare_with_existing():
    """Compare discovered devices with existing configuration"""
    print("\n=== Comparing with existing devices.json ===")
    
    devices_file = "/home/cnrdxn/projects/house-butler/artifacts/devices.json"
    if os.path.exists(devices_file):
        with open(devices_file, 'r') as f:
            existing_devices = json.load(f)
        
        print("Existing configuration:")
        for device in existing_devices:
            print(f"  Name: {device.get('name', 'Unknown')}")
            print(f"  ID: {device.get('id', 'Unknown')}")
            print(f"  IP: {device.get('ip', 'Unknown')}")
            print(f"  Category: {device.get('category', 'Unknown')}")
            print()
    else:
        print("No existing devices.json found")
        existing_devices = []
    
    return existing_devices

def test_specific_device_discovery():
    """Try to discover devices using different methods"""
    print("\n=== Testing alternative discovery methods ===")
    
    # Try to discover using the device ID from devices.json
    device_id = "ebe5f48ccf4a5fd1dcpjni"
    print(f"Looking for device ID: {device_id}")
    
    try:
        # Try to discover via cloud (if credentials are available)
        import tinytuya.core
        print("Attempting cloud discovery...")
        # This would require cloud credentials which we don't have in the test environment
    except Exception as e:
        print(f"Cloud discovery not available: {e}")

def main():
    print("Tuya Device Rediscovery Tool")
    print("=" * 50)
    
    # Compare with existing config first
    existing_devices = compare_with_existing()
    
    # Scan for devices
    discovered_devices = scan_for_devices()
    
    # Try alternative methods
    test_specific_device_discovery()
    
    print("\n" + "=" * 50)
    print("ANALYSIS:")
    
    if not discovered_devices:
        print("✗ No devices discovered on the network")
        print("\nPossible causes:")
        print("1. Device is powered off")
        print("2. Device is not connected to WiFi")
        print("3. Device is on a different network segment")
        print("4. Device is in pairing mode")
        print("5. Firewall is blocking discovery")
        
        print("\nTroubleshooting steps:")
        print("1. Check device power and WiFi connection")
        print("2. Try power cycling the device")
        print("3. Check router's connected devices list")
        print("4. Try the Tuya Smart app to verify device connectivity")
        
    else:
        print(f"✓ Found {len(discovered_devices)} device(s)")
        
        # Check if our known device is among them
        known_device_id = "ebe5f48ccf4a5fd1dcpjni"
        found_known_device = False
        
        for device in discovered_devices:
            if device.get('gwId') == known_device_id or device.get('id') == known_device_id:
                found_known_device = True
                print(f"✓ Found our curtain device at new IP: {device.get('ip', 'unknown')}")
                break
        
        if not found_known_device:
            print("✗ Our known curtain device was not found in the scan")
            print("This could mean the device has been reset or is using different credentials")

if __name__ == "__main__":
    main()