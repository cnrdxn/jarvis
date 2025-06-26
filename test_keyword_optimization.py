#!/usr/bin/env python3
"""
Test script to verify keyword optimization for function calling
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from classes.ModelsClassOpenAI import ConversationalModel

def test_keyword_detection():
    """Test the keyword detection functionality"""
    print("Testing keyword optimization for function calling...")
    
    # Create a model instance (this will load keywords)
    model = ConversationalModel()
    
    # Test cases
    test_cases = [
        # Should trigger function calling (contains keywords)
        ("What's the weather like today?", True),
        ("Turn on the lights", True),
        ("Schedule a meeting for tomorrow", True),
        ("Check my calendar", True),
        ("Set brightness to 50%", True),
        
        # Should NOT trigger function calling (no keywords)
        ("Hello there", False),
        ("How are you doing?", False),
        ("Tell me a joke", False),
        ("What do you think about that?", False),
        ("I'm feeling good today", False),
    ]
    
    print(f"Loaded {len(model.activation_keywords)} activation keywords")
    print("Keywords:", ", ".join(model.activation_keywords[:10]) + "..." if len(model.activation_keywords) > 10 else ", ".join(model.activation_keywords))
    print()
    
    all_passed = True
    for text, should_trigger in test_cases:
        result = model._contains_activation_keywords(text)
        status = "✓" if result == should_trigger else "✗"
        print(f"{status} '{text}' -> {result} (expected {should_trigger})")
        if result != should_trigger:
            all_passed = False
    
    print()
    if all_passed:
        print("🎉 All tests passed! Keyword optimization is working correctly.")
    else:
        print("❌ Some tests failed. Check the keyword list or logic.")

if __name__ == "__main__":
    test_keyword_detection()