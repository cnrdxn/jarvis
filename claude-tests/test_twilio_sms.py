#!/usr/bin/env python3
"""
Ultra simple Twilio SMS test script
Sends "hello" to +1 (970) 219-5822 to verify Twilio credentials work
"""

import sys
sys.path.append('..')

from classes.Config import Config
from twilio.rest import Client

def test_twilio_sms():
    try:
        # Load Twilio credentials directly from config file
        import configparser
        config = configparser.ConfigParser()
        config.read('../classes/conf.conf')
        
        account_sid = config.get("API_KEYS", "twilio_sid")
        auth_token = config.get("API_KEYS", "twilio-token")
        
        print(f"Using Twilio SID: {account_sid}")
        print(f"Auth token loaded: {'*' * len(auth_token)}")
        
        # Initialize Twilio client
        client = Client(account_sid, auth_token)
        
        # Get available phone numbers from account
        try:
            phone_numbers = client.incoming_phone_numbers.list()
            if phone_numbers:
                from_number = phone_numbers[0].phone_number
                print(f"Found Twilio phone number: {from_number}")
            else:
                print("❌ No phone numbers found in Twilio account")
                return
        except Exception as e:
            print(f"❌ Error getting phone numbers: {e}")
            return
        
        # Send test message
        message = client.messages.create(
            body="hello",
            from_=from_number,
            to="+19702195822"
        )
        
        print(f"✅ Message sent successfully!")
        print(f"Message SID: {message.sid}")
        print(f"Status: {message.status}")
        print(f"To: {message.to}")
        print(f"From: {message.from_}")
        
    except Exception as e:
        print(f"❌ Error sending SMS: {e}")
        print(f"Error type: {type(e).__name__}")
        
        # Check for common Twilio errors
        if "The 'From' number" in str(e):
            print("💡 Tip: You may need to verify the 'from' phone number in Twilio console")
        elif "The message From/To pair" in str(e):
            print("💡 Tip: Trial accounts can only send to verified numbers")
        elif "authenticate" in str(e).lower():
            print("💡 Tip: Check your Twilio SID and auth token")

if __name__ == "__main__":
    test_twilio_sms()