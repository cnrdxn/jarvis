#!/usr/bin/env python3
"""
Manual testing script for all three skills: WeatherSkill, CalendarSkill, and GoveeSkill
Run this script and follow the interactive prompts to test each skill's methods
"""

import sys
import os
import json
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from skills.WeatherSkill import Weather
from skills.CalendarSkill import Calendar
from skills.GoveeSkill import GoveeSkill
from skills.NewsSkill import News

def print_separator(title):
    print(f"\n{'='*50}")
    print(f" {title}")
    print(f"{'='*50}")

def print_result(result, title="Result"):
    print(f"\n--- {title} ---")
    if isinstance(result, dict):
        print(json.dumps(result, indent=2))
    else:
        print(result)
    print("-" * 20)

def test_weather_skill():
    print_separator("WEATHER SKILL TESTING")
    weather = Weather()
    
    while True:
        print("\nWeatherSkill Options:")
        print("1. Test build_weather_input_today (direct)")
        print("2. Test execute method")
        print("3. Back to main menu")
        
        choice = input("\nEnter choice (1-3): ").strip()
        
        if choice == "1":
            client_name = input("Enter client name (default='manual_test'): ").strip() or "manual_test"
            try:
                result = weather.build_weather_input_today(client_name)
                print_result(result, "Weather Input Today")
            except Exception as e:
                print(f"Error: {e}")
                
        elif choice == "2":
            client_name = input("Enter client name (default='manual_test'): ").strip() or "manual_test"
            payload = {
                "skill": "WeatherSkill",
                "action": "build_weather_input_today",
                "params": {
                    "client_name": client_name
                }
            }
            try:
                result = weather.execute(payload)
                print_result(result, "Execute Method Result")
            except Exception as e:
                print(f"Error: {e}")
                
        elif choice == "3":
            break
        else:
            print("Invalid choice, please try again.")

def test_calendar_skill():
    print_separator("CALENDAR SKILL TESTING")
    calendar = Calendar()
    
    while True:
        print("\nCalendarSkill Options:")
        print("1. Test get_events_for_n_days (direct)")
        print("2. Test build_calendar_input_n_days (direct)")
        print("3. Test execute method - get_events_for_n_days")
        print("4. Test execute method - build_calendar_input_n_days")
        print("5. Back to main menu")
        
        choice = input("\nEnter choice (1-5): ").strip()
        
        if choice == "1":
            try:
                num_days = int(input("Enter number of days (default=7): ").strip() or "7")
                result = calendar.get_events_for_n_days(num_days)
                print_result(result, f"Events for {num_days} days")
            except ValueError:
                print("Invalid number, using default of 7")
                result = calendar.get_events_for_n_days(7)
                print_result(result, "Events for 7 days")
            except Exception as e:
                print(f"Error: {e}")
                
        elif choice == "2":
            try:
                num_days = int(input("Enter number of days (default=7): ").strip() or "7")
                client_name = input("Enter client name (default='manual_test'): ").strip() or "manual_test"
                result = calendar.build_calendar_input_n_days(num_days, client_name)
                print_result(result, f"Calendar Input for {num_days} days")
            except ValueError:
                print("Invalid number, using default of 7")
                result = calendar.build_calendar_input_n_days(7, "manual_test")
                print_result(result, "Calendar Input for 7 days")
            except Exception as e:
                print(f"Error: {e}")
                
        elif choice == "3":
            try:
                num_days = int(input("Enter number of days (default=7): ").strip() or "7")
                payload = {
                    "skill": "CalendarSkill",
                    "action": "get_events_for_n_days",
                    "params": {
                        "num_days": num_days
                    }
                }
                result = calendar.execute(payload)
                print_result(result, "Execute Method - Get Events")
            except ValueError:
                print("Invalid number, using default of 7")
                payload = {
                    "skill": "CalendarSkill",
                    "action": "get_events_for_n_days",
                    "params": {"num_days": 7}
                }
                result = calendar.execute(payload)
                print_result(result, "Execute Method - Get Events")
            except Exception as e:
                print(f"Error: {e}")
                
        elif choice == "4":
            try:
                num_days = int(input("Enter number of days (default=7): ").strip() or "7")
                client_name = input("Enter client name (default='manual_test'): ").strip() or "manual_test"
                payload = {
                    "skill": "CalendarSkill",
                    "action": "build_calendar_input_n_days",
                    "params": {
                        "num_days": num_days,
                        "client_name": client_name
                    }
                }
                result = calendar.execute(payload)
                print_result(result, "Execute Method - Build Calendar Input")
            except ValueError:
                print("Invalid number, using default values")
                payload = {
                    "skill": "CalendarSkill",
                    "action": "build_calendar_input_n_days",
                    "params": {"num_days": 7, "client_name": "manual_test"}
                }
                result = calendar.execute(payload)
                print_result(result, "Execute Method - Build Calendar Input")
            except Exception as e:
                print(f"Error: {e}")
                
        elif choice == "5":
            break
        else:
            print("Invalid choice, please try again.")

def test_govee_skill():
    print_separator("GOVEE SKILL TESTING")
    govee = GoveeSkill()
    
    while True:
        print("\nGoveeSkill Options:")
        print("1. Test get_devices (direct)")
        print("2. Test turn_on_plug (direct)")
        print("3. Test turn_off_plug (direct)")
        print("4. Test turn_on_led_strip (direct)")
        print("5. Test turn_off_led_strip (direct)")
        print("6. Test execute method - get_devices")
        print("7. Test execute method - device control")
        print("8. Back to main menu")
        
        choice = input("\nEnter choice (1-8): ").strip()
        
        if choice == "1":
            format_type = input("Enter format type (developer/jarvis, default='developer'): ").strip() or "developer"
            try:
                result = govee.get_devices(format_type)
                print_result(result, f"Devices ({format_type} format)")
            except Exception as e:
                print(f"Error: {e}")
                
        elif choice == "2":
            device_name = input("Enter device name: ").strip()
            if device_name:
                try:
                    result = govee.turn_on_plug(device_name)
                    print_result(result, f"Turn On Plug '{device_name}'")
                except Exception as e:
                    print(f"Error: {e}")
            else:
                print("Device name required")
                
        elif choice == "3":
            device_name = input("Enter device name: ").strip()
            if device_name:
                try:
                    result = govee.turn_off_plug(device_name)
                    print_result(result, f"Turn Off Plug '{device_name}'")
                except Exception as e:
                    print(f"Error: {e}")
            else:
                print("Device name required")
                
        elif choice == "4":
            device_name = input("Enter device name: ").strip()
            if device_name:
                try:
                    result = govee.turn_on_led_strip(device_name)
                    print_result(result, f"Turn On LED Strip '{device_name}'")
                except Exception as e:
                    print(f"Error: {e}")
            else:
                print("Device name required")
                
        elif choice == "5":
            device_name = input("Enter device name: ").strip()
            if device_name:
                try:
                    result = govee.turn_off_led_strip(device_name)
                    print_result(result, f"Turn Off LED Strip '{device_name}'")
                except Exception as e:
                    print(f"Error: {e}")
            else:
                print("Device name required")
                
        elif choice == "6":
            format_type = input("Enter format type (developer/jarvis, default='developer'): ").strip() or "developer"
            payload = {
                "skill": "GoveeSkill",
                "action": "get_devices",
                "params": {
                    "format_type": format_type
                }
            }
            try:
                result = govee.execute(payload)
                print_result(result, "Execute Method - Get Devices")
            except Exception as e:
                print(f"Error: {e}")
                
        elif choice == "7":
            print("\nAvailable actions:")
            print("  - turn_on_plug")
            print("  - turn_off_plug") 
            print("  - turn_on_led_strip")
            print("  - turn_off_led_strip")
            
            action = input("Enter action: ").strip()
            device_name = input("Enter device name: ").strip()
            
            if action and device_name:
                payload = {
                    "skill": "GoveeSkill",
                    "action": action,
                    "params": {
                        "device_name": device_name
                    }
                }
                try:
                    result = govee.execute(payload)
                    print_result(result, f"Execute Method - {action}")
                except Exception as e:
                    print(f"Error: {e}")
            else:
                print("Both action and device name required")
                
        elif choice == "8":
            break
        else:
            print("Invalid choice, please try again.")

def test_news_skill():
    print_separator("NEWS SKILL TESTING")
    news = News()
    
    while True:
        print("\nNewsSkill Options:")
        print("1. Test get_news_headlines_voice (direct)")
        print("2. Test get_news_headlines_display (direct)")
        print("3. Test execute method - voice headlines")
        print("4. Test execute method - display headlines")
        print("5. Back to main menu")
        
        choice = input("\nEnter choice (1-5): ").strip()
        
        if choice == "1":
            keyword = input("Enter keyword (leave empty for general news): ").strip()
            try:
                num_stories = int(input("Enter number of stories (default=5): ").strip() or "5")
            except ValueError:
                num_stories = 5
            country = input("Enter country code (default='us'): ").strip() or "us"
            
            try:
                result = news.get_news_headlines_voice(keyword, num_stories, country)
                print_result(result, "Voice Headlines")
            except Exception as e:
                print(f"Error: {e}")
                
        elif choice == "2":
            keyword = input("Enter keyword (leave empty for general news): ").strip()
            try:
                num_stories = int(input("Enter number of stories (default=5): ").strip() or "5")
            except ValueError:
                num_stories = 5
            country = input("Enter country code (default='us'): ").strip() or "us"
            
            try:
                result = news.get_news_headlines_display(keyword, num_stories, country)
                print_result(result, "Display Headlines")
            except Exception as e:
                print(f"Error: {e}")
                
        elif choice == "3":
            keyword = input("Enter keyword (leave empty for general news): ").strip()
            try:
                num_stories = int(input("Enter number of stories (default=5): ").strip() or "5")
            except ValueError:
                num_stories = 5
            country = input("Enter country code (default='us'): ").strip() or "us"
            
            payload = {
                "skill": "NewsSkill",
                "action": "get_news_headlines_voice",
                "params": {
                    "keyword": keyword,
                    "num_stories": num_stories,
                    "country": country
                }
            }
            try:
                result = news.execute(payload)
                print_result(result, "Execute Method - Voice Headlines")
            except Exception as e:
                print(f"Error: {e}")
                
        elif choice == "4":
            keyword = input("Enter keyword (leave empty for general news): ").strip()
            try:
                num_stories = int(input("Enter number of stories (default=5): ").strip() or "5")
            except ValueError:
                num_stories = 5
            country = input("Enter country code (default='us'): ").strip() or "us"
            
            payload = {
                "skill": "NewsSkill",
                "action": "get_news_headlines_display",
                "params": {
                    "keyword": keyword,
                    "num_stories": num_stories,
                    "country": country
                }
            }
            try:
                result = news.execute(payload)
                print_result(result, "Execute Method - Display Headlines")
            except Exception as e:
                print(f"Error: {e}")
                
        elif choice == "5":
            break
        else:
            print("Invalid choice, please try again.")

def main():
    print_separator("SKILL MANUAL TESTER")
    print("This script allows you to manually test all four skills:")
    print("- WeatherSkill")
    print("- CalendarSkill") 
    print("- GoveeSkill")
    print("- NewsSkill")
    print("\nYou can test both direct method calls and the new execute() methods.")
    
    while True:
        print_separator("MAIN MENU")
        print("1. Test WeatherSkill")
        print("2. Test CalendarSkill")
        print("3. Test GoveeSkill")
        print("4. Test NewsSkill")
        print("5. Exit")
        
        choice = input("\nEnter choice (1-5): ").strip()
        
        if choice == "1":
            test_weather_skill()
        elif choice == "2":
            test_calendar_skill()
        elif choice == "3":
            test_govee_skill()
        elif choice == "4":
            test_news_skill()
        elif choice == "5":
            print("\nExiting... Goodbye!")
            break
        else:
            print("Invalid choice, please try again.")

if __name__ == "__main__":
    main()