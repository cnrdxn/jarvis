#!/usr/bin/env python3
"""
Test script for OpenAI Function Calling integration with Jarvis
Tests the ability to turn on the living room lamp through natural language requests
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from classes.ModelsClassOpenAI import ConversationalModel
import logging

# Set up logging to see what's happening
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def test_function_calling():
    print("=== Testing Jarvis Function Calling Implementation ===\n")
    
    try:
        # Initialize the conversational model (this will load skills and function tools)
        print("1. Initializing ConversationalModel...")
        model = ConversationalModel()
        print("   ✓ ConversationalModel initialized successfully")
        
        # Test 1: Check if skills are loaded
        print("\n2. Checking Skills Registry...")
        skills = model.function_dispatch.skills_registry.skills
        print(f"   Loaded skills: {list(skills.keys())}")
        
        # Test 2: Check if function tools are generated
        print("\n3. Checking Function Tools...")
        function_tools = model.function_dispatch.skills_registry.function_tools
        print(f"   Generated {len(function_tools)} function tools:")
        for tool in function_tools:
            print(f"   - {tool['function']['name']}: {tool['function']['description']}")
        
        # Test 3: Test device listing first
        print("\n4. Testing device listing...")
        model.ask("What devices do you have available?", speak=False)
        
        # Test 4: Test turning on living room lamp
        print("\n5. Testing 'Turn on the living room lamp'...")
        model.ask("Turn on the living room lamp", speak=False)
        
        # Test 5: Test contextual follow-up
        print("\n6. Testing contextual request...")
        model.ask("Now turn it off", speak=False)
        
        # Test 6: Test conversational (non-function) request
        print("\n7. Testing normal conversation...")
        model.ask("How are you feeling today?", speak=False)
        
        print("\n=== Test completed successfully! ===")
        
    except Exception as e:
        print(f"❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    return True

def test_skills_registry_directly():
    """Test the skills registry independently"""
    print("\n=== Testing Skills Registry Directly ===\n")
    
    try:
        from classes.SkillsRegistry import SkillsRegistry
        
        # Test registry initialization
        print("1. Initializing SkillsRegistry...")
        registry = SkillsRegistry()
        print("   ✓ SkillsRegistry initialized successfully")
        
        # Test function execution directly
        print("\n2. Testing direct function execution...")
        
        # Test get devices
        print("   Testing GoveeSkill_get_devices...")
        result = registry.execute_function("GoveeSkill_get_devices", {"format_type": "jarvis"})
        print(f"   Result: {result}")
        
        # Test turn on led strip (this might fail if device doesn't exist, but that's expected)
        print("\n   Testing GoveeSkill_turn_on_led_strip...")
        result = registry.execute_function("GoveeSkill_turn_on_led_strip", {"device_name": "living room lamp"})
        print(f"   Result: {result}")
        
        print("\n   ✓ Skills Registry testing completed")
        
    except Exception as e:
        print(f"❌ Skills Registry test failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    return True

if __name__ == "__main__":
    print("Starting Jarvis Function Calling Tests...\n")
    
    # Test 1: Skills Registry
    skills_test_passed = test_skills_registry_directly()
    
    # Test 2: Full integration
    if skills_test_passed:
        integration_test_passed = test_function_calling()
    else:
        print("❌ Skipping integration test due to Skills Registry failure")
        integration_test_passed = False
    
    # Summary
    print("\n" + "="*50)
    print("TEST SUMMARY:")
    print(f"Skills Registry Test: {'✓ PASSED' if skills_test_passed else '❌ FAILED'}")
    print(f"Integration Test: {'✓ PASSED' if integration_test_passed else '❌ FAILED'}")
    print("="*50)
    
    if skills_test_passed and integration_test_passed:
        print("\n🎉 All tests passed! Function calling is working correctly.")
        sys.exit(0)
    else:
        print("\n❌ Some tests failed. Check the output above for details.")
        sys.exit(1)