#!/usr/bin/env python3
"""
Test the improved TuyaSkill with faster timeout handling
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

def test_quick_response_times():
    """Test that the improved skill responds quickly when device is offline"""
    print("=== Testing Improved TuyaSkill Response Times ===")
    skill = TuyaSkill()
    
    # Test different operations and measure response times
    operations = [
        ("get_blind_status", "curtain"),
        ("close_blind", "curtain"),
        ("open_blind", "curtain"),
        ("control_blind", "curtain", "close")
    ]
    
    for operation in operations:
        print(f"\nTesting {operation[0]}...")
        start_time = time.time()
        
        try:
            if operation[0] == "get_blind_status":
                result = skill.get_blind_status(operation[1])
            elif operation[0] == "close_blind":
                result = skill.close_blind(operation[1])
            elif operation[0] == "open_blind":
                result = skill.open_blind(operation[1])
            elif operation[0] == "control_blind":
                result = skill.control_blind(operation[1], operation[2])
            
            end_time = time.time()
            duration = end_time - start_time
            
            print(f"  Operation took {duration:.2f} seconds")
            print(f"  Result: {result}")
            
            # Check if response was fast (should be under 10 seconds now)
            if duration < 10:
                print(f"  ✓ Fast response achieved!")
            else:
                print(f"  ✗ Still too slow ({duration:.2f}s)")
                
        except Exception as e:
            end_time = time.time()
            duration = end_time - start_time
            print(f"  Exception after {duration:.2f} seconds: {e}")

def test_execute_method():
    """Test the execute method with standardized payloads"""
    print("\n=== Testing Execute Method with Standardized Payloads ===")
    skill = TuyaSkill()
    
    payloads = [
        {
            "skill": "TuyaSkill",
            "action": "get_blind_status",
            "params": {
                "device_name": "curtain"
            }
        },
        {
            "skill": "TuyaSkill", 
            "action": "close_blind",
            "params": {
                "device_name": "curtain"
            }
        },
        {
            "skill": "TuyaSkill",
            "action": "control_blind",
            "params": {
                "device_name": "curtain",
                "action": "close"
            }
        }
    ]
    
    for i, payload in enumerate(payloads, 1):
        print(f"\nTesting payload {i}: {payload['action']}")
        start_time = time.time()
        
        try:
            result = skill.execute(payload)
            end_time = time.time()
            duration = end_time - start_time
            
            print(f"  Execution took {duration:.2f} seconds")
            print(f"  Result: {result}")
            
            if duration < 10:
                print(f"  ✓ Fast response achieved!")
            else:
                print(f"  ✗ Still too slow ({duration:.2f}s)")
                
        except Exception as e:
            end_time = time.time()
            duration = end_time - start_time
            print(f"  Exception after {duration:.2f} seconds: {e}")

def test_error_messages():
    """Test that error messages are clear and helpful"""
    print("\n=== Testing Error Message Quality ===")
    skill = TuyaSkill()
    
    # Test getting status for offline device
    print("Testing status check for offline device...")
    status = skill.get_blind_status("curtain")
    
    if isinstance(status, dict):
        print(f"Status response structure:")
        for key, value in status.items():
            print(f"  {key}: {value}")
        
        if not status.get("online", True) and "error" in status:
            print("✓ Clear offline status with error message")
        else:
            print("✗ Status response could be clearer")
    else:
        print(f"✗ Unexpected status response type: {type(status)}")

def main():
    """Run all improved tests"""
    print("Testing Improved TuyaSkill Implementation")
    print("=" * 60)
    
    test_quick_response_times()
    test_execute_method()
    test_error_messages()
    
    print("\n" + "=" * 60)
    print("SUMMARY:")
    print("The improved TuyaSkill should now:")
    print("1. Respond in ~3-5 seconds instead of 30+ seconds when device is offline")  
    print("2. Provide clear error messages indicating device is offline")
    print("3. Use proper timeout settings to avoid long hangs")
    print("4. Perform quick connectivity checks before attempting operations")

if __name__ == "__main__":
    main()