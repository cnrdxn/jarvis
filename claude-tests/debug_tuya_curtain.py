#!/usr/bin/env python3
"""
Debug script for Tuya curtain control issues.
Tests connectivity, device status, and command execution.
"""

import sys
import os
import time
import logging

# Add the parent directory to sys.path to import skills
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from skills.TuyaSkill import TuyaSkill

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def test_device_discovery():
    """Test if devices are discovered and loaded properly"""
    print("=== Testing Device Discovery ===")
    skill = TuyaSkill()
    
    devices = skill.get_devices("developer")
    print(f"Discovered devices: {devices}")
    
    # Check for blind devices specifically
    for device_name, device_info in skill.devices.items():
        print(f"Device: {device_name}")
        print(f"  Original name: {device_info['name']}")
        print(f"  Is blind: {device_info['is_blind']}")
        print(f"  Category: {device_info['category']}")
        print(f"  IP: {device_info['ip']}")
        print(f"  Version: {device_info['version']}")
        print()

def test_device_connectivity():
    """Test connectivity to each device"""
    print("=== Testing Device Connectivity ===")
    skill = TuyaSkill()
    
    for device_name, device_info in skill.devices.items():
        print(f"Testing connectivity to {device_info['name']} ({device_name})...")
        
        # Test if we can get device connection
        connection = skill._get_device_connection(device_name)
        if connection:
            print(f"  ✓ Connection established")
            
            # Test device status with timeout
            try:
                print(f"  Testing status query...")
                start_time = time.time()
                status = connection.status()
                end_time = time.time()
                
                print(f"  Status query took {end_time - start_time:.2f} seconds")
                if status:
                    print(f"  Device status: {status}")
                else:
                    print(f"  ✗ No status returned")
                    
            except Exception as e:
                print(f"  ✗ Status query failed: {e}")
        else:
            print(f"  ✗ Failed to establish connection")
        print()

def test_curtain_matching():
    """Test how curtain name matching works"""
    print("=== Testing Curtain Name Matching ===")
    skill = TuyaSkill()
    
    test_names = ["curtain", "curtains", "blind", "blinds", "the curtain"]
    
    for test_name in test_names:
        print(f"Testing name: '{test_name}'")
        device_info = skill._find_device_by_name(test_name)
        if device_info:
            print(f"  ✓ Matched to: {device_info['name']}")
        else:
            print(f"  ✗ No match found")
        print()

def test_curtain_control():
    """Test curtain control commands with timing"""
    print("=== Testing Curtain Control Commands ===")
    skill = TuyaSkill()
    
    # Test different ways to reference the curtain
    test_names = ["curtain", "窗帘电动轨道"]
    
    for device_name in test_names:
        print(f"Testing control with name: '{device_name}'")
        
        # Test getting status first
        print("  Getting initial status...")
        start_time = time.time()
        status = skill.get_blind_status(device_name)
        end_time = time.time()
        print(f"  Status query took {end_time - start_time:.2f} seconds")
        print(f"  Status: {status}")
        
        # Test close command
        print("  Testing close command...")
        start_time = time.time()
        try:
            result = skill.close_blind(device_name)
            end_time = time.time()
            print(f"  Close command took {end_time - start_time:.2f} seconds")
            print(f"  Result: {result}")
        except Exception as e:
            end_time = time.time()
            print(f"  Close command failed after {end_time - start_time:.2f} seconds: {e}")
        
        print()
        break  # Only test first working name

def test_direct_tinytuya():
    """Test direct TinyTuya communication without skill wrapper"""
    print("=== Testing Direct TinyTuya Communication ===")
    
    import tinytuya
    
    # Use device info from devices.json
    device_id = "ebe5f48ccf4a5fd1dcpjni"
    device_ip = "192.168.0.63"
    device_key = "hj|3RcrI3Bh8c_4."
    version = "3.3"
    
    print(f"Creating direct connection to {device_ip}...")
    device = tinytuya.Device(
        dev_id=device_id,
        address=device_ip,
        local_key=device_key,
        version=version
    )
    
    # Test status
    print("Testing direct status query...")
    start_time = time.time()
    try:
        status = device.status()
        end_time = time.time()
        print(f"Direct status query took {end_time - start_time:.2f} seconds")
        print(f"Status: {status}")
        
        if status and 'dps' in status:
            print("Available DPS values:")
            for key, value in status['dps'].items():
                print(f"  DPS {key}: {value}")
    except Exception as e:
        end_time = time.time()
        print(f"Direct status query failed after {end_time - start_time:.2f} seconds: {e}")

def main():
    """Run all debug tests"""
    print("Starting Tuya curtain debugging...")
    print("=" * 50)
    
    test_device_discovery()
    test_device_connectivity()
    test_curtain_matching()
    test_direct_tinytuya()
    test_curtain_control()
    
    print("=" * 50)
    print("Debug testing complete.")

if __name__ == "__main__":
    main()