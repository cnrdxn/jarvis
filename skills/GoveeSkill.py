import requests
import uuid
import json
import logging
import time
from datetime import datetime, timedelta

from classes.Config import Config

class GoveeSkill:
    def __init__(self):
        self.api_key = Config().get_key("API_KEYS", "govee")
        self.base_url = "https://openapi.api.govee.com"
        self.headers = {
            "Govee-API-Key": self.api_key,
            "Content-Type": "application/json"
        }
        self.timeout = 10
        self.device_cache = {}
        self.cache_timestamp = None
        self.cache_duration = timedelta(minutes=5)
        
        # Initialize device cache
        self._refresh_device_cache()
    
    def _generate_request_id(self):
        return str(uuid.uuid4())
    
    def _refresh_device_cache(self):
        try:
            devices_data = self.get_devices("developer")
            if devices_data and "devices" in devices_data:
                self.device_cache = {}
                for device in devices_data["devices"]:
                    # Govee devices are always online if they appear in the response
                    device_name = device.get("device_name", "").lower()
                    self.device_cache[device_name] = {
                        "sku": device.get("sku"),
                        "device": device.get("device"),
                        "device_name": device.get("device_name"),
                        "device_type": self._determine_device_type(device),
                        "online": True  # Assume online if in response
                    }
                self.cache_timestamp = datetime.now()
                logging.info(f"Device cache refreshed with {len(self.device_cache)} devices")
        except Exception as e:
            logging.error(f"Failed to refresh device cache: {e}")
    
    def _determine_device_type(self, device):
        device_type = device.get("type", "")
        capabilities = device.get("capabilities", [])
        
        # Check device type first
        if "socket" in device_type:
            return "plug"
        elif "light" in device_type:
            # Check if it has color capabilities to determine if it's LED strip
            has_color = any("color" in cap.get("type", "").lower() for cap in capabilities)
            return "led_strip" if has_color else "light"
        
        # Fallback to capability-based detection
        has_color = any("color" in cap.get("type", "").lower() for cap in capabilities)
        if has_color:
            return "led_strip"
        
        has_on_off = any("on_off" in cap.get("type", "").lower() for cap in capabilities)
        if has_on_off:
            return "plug"
        
        return "unknown"
    
    def _find_device_by_name(self, device_name):
        # Check if cache needs refresh
        if (self.cache_timestamp is None or 
            datetime.now() - self.cache_timestamp > self.cache_duration):
            self._refresh_device_cache()
        
        device_name_lower = device_name.lower()
        
        # Exact match first
        if device_name_lower in self.device_cache:
            return self.device_cache[device_name_lower]
        
        # Partial match
        for cached_name, device_info in self.device_cache.items():
            if device_name_lower in cached_name or cached_name in device_name_lower:
                return device_info
        
        return None
    
    def _send_control_command(self, sku, device, value):
        url = f"{self.base_url}/router/api/v1/device/control"
        
        payload = {
            "requestId": self._generate_request_id(),
            "payload": {
                "sku": sku,
                "device": device,
                "capability": {
                    "type": "devices.capabilities.on_off",
                    "instance": "powerSwitch",
                    "value": value
                }
            }
        }
        
        try:
            response = requests.post(url, json=payload, headers=self.headers, timeout=self.timeout)
            
            if response.status_code == 200:
                result = response.json()
                if result.get("code") == 200:
                    return True
                else:
                    logging.error(f"API error: {result.get('message', 'Unknown error')}")
                    return False
            elif response.status_code == 429:
                logging.error("Rate limit exceeded. Please wait before making more requests.")
                return False
            elif response.status_code == 401:
                logging.error("Invalid API key. Please check your Govee API credentials.")
                return False
            else:
                logging.error(f"HTTP {response.status_code}: {response.text}")
                return False
                
        except requests.exceptions.Timeout:
            logging.error("Request timed out")
            return False
        except requests.exceptions.RequestException as e:
            logging.error(f"Network error: {e}")
            return False
    
    def get_devices(self, format_type="developer"):
        url = f"{self.base_url}/router/api/v1/user/devices"
        
        try:
            response = requests.get(url, headers=self.headers, timeout=self.timeout)
            
            if response.status_code == 200:
                data = response.json()
                
                if format_type == "jarvis":
                    # Convert to Jarvis format
                    result = {
                        "plugs": [],
                        "led_strips": []
                    }
                    
                    for device in data.get("data", []):
                        device_name = device.get("deviceName", "")
                        device_type = self._determine_device_type(device)
                        
                        if device_type == "plug":
                            result["plugs"].append(device_name)
                        elif device_type in ["led_strip", "light"]:
                            result["led_strips"].append(device_name)
                    
                    return result
                else:
                    # Return developer format
                    devices = data.get("data", [])
                    return {
                        "devices": [
                            {
                                "sku": device.get("sku"),
                                "device": device.get("device"),
                                "device_name": device.get("deviceName"),
                                "device_type": self._determine_device_type(device),
                                "capabilities": device.get("capabilities", []),
                                "online": True  # Assume online if in response
                            }
                            for device in devices
                        ],
                        "total_count": len(devices)
                    }
            elif response.status_code == 429:
                logging.error("Rate limit exceeded")
                return None
            elif response.status_code == 401:
                logging.error("Invalid API key")
                return None
            else:
                logging.error(f"HTTP {response.status_code}: {response.text}")
                return None
                
        except requests.exceptions.Timeout:
            logging.error("Request timed out")
            return None
        except requests.exceptions.RequestException as e:
            logging.error(f"Network error: {e}")
            return None
    
    def turn_on_plug(self, device_name):
        device_info = self._find_device_by_name(device_name)
        
        if not device_info:
            logging.error(f"Device '{device_name}' not found")
            return False
        
        if device_info["device_type"] != "plug":
            logging.error(f"Device '{device_name}' is not a plug")
            return False
        
        if not device_info["online"]:
            logging.error(f"Device '{device_name}' is offline")
            return False
        
        return self._send_control_command(
            device_info["sku"], 
            device_info["device"], 
            1
        )
    
    def turn_off_plug(self, device_name):
        device_info = self._find_device_by_name(device_name)
        
        if not device_info:
            logging.error(f"Device '{device_name}' not found")
            return False
        
        if device_info["device_type"] != "plug":
            logging.error(f"Device '{device_name}' is not a plug")
            return False
        
        if not device_info["online"]:
            logging.error(f"Device '{device_name}' is offline")
            return False
        
        return self._send_control_command(
            device_info["sku"], 
            device_info["device"], 
            0
        )
    
    def turn_on_led_strip(self, device_name):
        device_info = self._find_device_by_name(device_name)
        
        if not device_info:
            logging.error(f"Device '{device_name}' not found")
            return False
        
        if device_info["device_type"] != "led_strip":
            logging.error(f"Device '{device_name}' is not an LED strip")
            return False
        
        if not device_info["online"]:
            logging.error(f"Device '{device_name}' is offline")
            return False
        
        return self._send_control_command(
            device_info["sku"], 
            device_info["device"], 
            1
        )
    
    def turn_off_led_strip(self, device_name):
        device_info = self._find_device_by_name(device_name)
        
        if not device_info:
            logging.error(f"Device '{device_name}' not found")
            return False
        
        if device_info["device_type"] != "led_strip":
            logging.error(f"Device '{device_name}' is not an LED strip")
            return False
        
        if not device_info["online"]:
            logging.error(f"Device '{device_name}' is offline")
            return False
        
        return self._send_control_command(
            device_info["sku"], 
            device_info["device"], 
            0
        )
    
    def turn_on_device(self, device_name):
        """
        Smart generic method - detects device type from cache and calls appropriate method
        """
        device_info = self._find_device_by_name(device_name)
        
        if not device_info:
            logging.error(f"Device '{device_name}' not found")
            return False
        
        device_type = device_info["device_type"]
        
        if device_type == "plug":
            return self.turn_on_plug(device_name)
        elif device_type in ["led_strip", "light"]:
            return self.turn_on_led_strip(device_name)
        else:
            logging.error(f"Device '{device_name}' has unsupported type: {device_type}")
            return False
    
    def turn_off_device(self, device_name):
        """
        Smart generic method - detects device type from cache and calls appropriate method
        """
        device_info = self._find_device_by_name(device_name)
        
        if not device_info:
            logging.error(f"Device '{device_name}' not found")
            return False
        
        device_type = device_info["device_type"]
        
        if device_type == "plug":
            return self.turn_off_plug(device_name)
        elif device_type in ["led_strip", "light"]:
            return self.turn_off_led_strip(device_name)
        else:
            logging.error(f"Device '{device_name}' has unsupported type: {device_type}")
            return False

    def execute(self, payload):
        """
        Standardized entry point for all GoveeSkill actions
        Expected payload format:
        {
            "skill": "GoveeSkill",
            "action": "turn_on_plug",
            "params": {
                "device_name": "living room lamp"
            }
        }
        """
        try:
            action = payload.get("action")
            params = payload.get("params", {})
            
            # Validate action exists
            if not hasattr(self, action):
                return {
                    "success": False,
                    "error": f"Action '{action}' not supported",
                    "available_actions": ["get_devices", "turn_on_plug", "turn_off_plug", "turn_on_led_strip", "turn_off_led_strip", "turn_on_device", "turn_off_device"]
                }
            
            # Execute the method
            method = getattr(self, action)
            
            # Handle methods that don't take parameters (like get_devices)
            if action == "get_devices":
                format_type = params.get("format_type", "developer")
                result = method(format_type)
            else:
                # For device control methods, extract device_name
                device_name = params.get("device_name")
                if not device_name:
                    return {
                        "success": False,
                        "error": "device_name parameter is required"
                    }
                result = method(device_name)
            
            # Return standardized response
            if action == "get_devices":
                return {
                    "success": True,
                    "action": action,
                    "result": result
                }
            else:
                return {
                    "success": result,
                    "action": action,
                    "device_name": params.get("device_name"),
                    "message": f"Device control {'successful' if result else 'failed'}"
                }
                
        except Exception as e:
            logging.error(f"Error executing GoveeSkill action: {e}")
            return {
                "success": False,
                "error": str(e)
            }