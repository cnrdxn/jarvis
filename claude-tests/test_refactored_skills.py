#!/usr/bin/env python3
"""
Test script to verify the refactored WeatherSkill and CalendarSkill execute methods work correctly
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from skills.WeatherSkill import Weather
from skills.CalendarSkill import Calendar

def test_weather_skill():
    print("=== Testing WeatherSkill ===")
    
    try:
        # Test direct method call
        print("Testing direct method call...")
        weather = Weather()
        direct_result = weather.build_weather_input_today("test_client")
        print(f"Direct call successful: {type(direct_result)} length={len(direct_result)}")
        
        # Test execute method
        print("Testing execute method...")
        payload = {
            "skill": "WeatherSkill",
            "action": "build_weather_input_today",
            "params": {
                "client_name": "test_client"
            }
        }
        
        execute_result = weather.execute(payload)
        print(f"Execute result: {execute_result}")
        
        if execute_result.get("success"):
            print("✅ WeatherSkill execute method works correctly")
            # Compare results
            if direct_result == execute_result.get("result"):
                print("✅ Direct call and execute method return identical results")
            else:
                print("❌ Results differ between direct call and execute method")
        else:
            print(f"❌ WeatherSkill execute method failed: {execute_result.get('error')}")
            
    except Exception as e:
        print(f"❌ WeatherSkill test failed with exception: {e}")

def test_calendar_skill():
    print("\n=== Testing CalendarSkill ===")
    
    try:
        # Test direct method calls
        print("Testing direct method calls...")
        calendar = Calendar()
        
        # Test get_events_for_n_days
        direct_events = calendar.get_events_for_n_days(3)
        print(f"Direct get_events_for_n_days successful: {type(direct_events)} length={len(direct_events)}")
        
        # Test build_calendar_input_n_days  
        direct_input = calendar.build_calendar_input_n_days(3, "test_client")
        print(f"Direct build_calendar_input_n_days successful: {type(direct_input)} length={len(direct_input)}")
        
        # Test execute method for get_events_for_n_days
        print("Testing execute method for get_events_for_n_days...")
        payload1 = {
            "skill": "CalendarSkill",
            "action": "get_events_for_n_days",
            "params": {
                "num_days": 3
            }
        }
        
        execute_result1 = calendar.execute(payload1)
        print(f"Execute result 1: success={execute_result1.get('success')}")
        
        if execute_result1.get("success"):
            if direct_events == execute_result1.get("result"):
                print("✅ get_events_for_n_days: Direct call and execute method return identical results")
            else:
                print("❌ get_events_for_n_days: Results differ")
        
        # Test execute method for build_calendar_input_n_days
        print("Testing execute method for build_calendar_input_n_days...")
        payload2 = {
            "skill": "CalendarSkill",
            "action": "build_calendar_input_n_days",
            "params": {
                "num_days": 3,
                "client_name": "test_client"
            }
        }
        
        execute_result2 = calendar.execute(payload2)
        print(f"Execute result 2: success={execute_result2.get('success')}")
        
        if execute_result2.get("success"):
            if direct_input == execute_result2.get("result"):
                print("✅ build_calendar_input_n_days: Direct call and execute method return identical results")
            else:
                print("❌ build_calendar_input_n_days: Results differ")
            print("✅ CalendarSkill execute method works correctly")
        else:
            print(f"❌ CalendarSkill execute method failed: {execute_result2.get('error')}")
            
    except Exception as e:
        print(f"❌ CalendarSkill test failed with exception: {e}")

def test_error_handling():
    print("\n=== Testing Error Handling ===")
    
    # Test invalid action
    weather = Weather()
    invalid_payload = {
        "skill": "WeatherSkill", 
        "action": "nonexistent_method",
        "params": {}
    }
    
    result = weather.execute(invalid_payload)
    if not result.get("success") and "not supported" in result.get("error", ""):
        print("✅ Error handling for invalid action works correctly")
    else:
        print(f"❌ Error handling failed: {result}")

if __name__ == "__main__":
    test_weather_skill()
    test_calendar_skill()
    test_error_handling()
    print("\n=== Testing Complete ===")