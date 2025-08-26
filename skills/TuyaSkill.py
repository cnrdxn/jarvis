import tinytuya
import json
import logging
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any

class TuyaSkill:
    def __init__(self):
        """Initialize TuyaSkill with local device control using devices.json"""
        self.devices = {}
        self.device_connections = {}
        self.device_cache_timestamp = None
        self.cache_duration = timedelta(minutes=5)
        
        # Load devices from local configuration
        self._load_local_devices()
        
        # Initialize device connections
        self._initialize_device_connections()
    
    def _load_local_devices(self):
        """Load device information from devices.json created by TinyTuya wizard"""
        devices_file = "artifacts/devices.json"
        
        if not os.path.exists(devices_file):
            logging.warning(f"No {devices_file} found. Run 'python3 -m tinytuya wizard' first.")
            return
        
        try:
            with open(devices_file, 'r') as f:
                device_list = json.load(f)
            
            # Convert list to dictionary for easier access
            self.devices = {}
            for device in device_list:
                device_name = device.get("name", "").lower()
                device_id = device.get("id", "")
                
                # Determine if this is a blind/curtain device
                category = device.get("category", "")
                is_blind = category in ["cl", "clkg", "curtain", "blind"] or \
                          "blind" in device_name or "curtain" in device_name or \
                          "窗帘" in device_name
                
                self.devices[device_name] = {
                    "id": device_id,
                    "name": device.get("name", ""),
                    "ip": device.get("ip", ""),
                    "key": device.get("key", ""),
                    "version": device.get("version", "3.3"),
                    "category": category,
                    "is_blind": is_blind,
                    "mac": device.get("mac", ""),
                    "model": device.get("model", "")
                }
            
            logging.info(f"Loaded {len(self.devices)} local Tuya devices")
            self.device_cache_timestamp = datetime.now()
            
        except Exception as e:
            logging.error(f"Failed to load devices from {devices_file}: {e}")
    
    def _initialize_device_connections(self):
        """Initialize TinyTuya device connections for all devices"""
        for device_name, device_info in self.devices.items():
            try:
                device_id = device_info["id"]
                device_ip = device_info["ip"]
                device_key = device_info["key"]
                version = device_info["version"]
                
                if device_ip and device_key:
                    # Create TinyTuya device connection with timeout settings
                    device_connection = tinytuya.Device(
                        dev_id=device_id,
                        address=device_ip,
                        local_key=device_key,
                        version=version
                    )
                    
                    # Set connection timeout to 5 seconds for faster failure detection
                    device_connection.set_socketTimeout(5)
                    device_connection.set_socketRetryLimit(1)
                    
                    self.device_connections[device_name] = device_connection
                    logging.info(f"Initialized connection for {device_name} ({device_ip})")
                else:
                    logging.warning(f"Missing IP or key for device {device_name}")
                    
            except Exception as e:
                logging.error(f"Failed to initialize connection for {device_name}: {e}")
    
    def _find_device_by_name(self, device_name: str) -> Optional[Dict[str, Any]]:
        """Find device by name with fuzzy matching and keyword matching"""
        device_name_lower = device_name.lower().strip()
        
        # Remove common articles
        device_name_lower = device_name_lower.replace("the ", "").replace("my ", "")
        
        # Exact match first
        if device_name_lower in self.devices:
            return self.devices[device_name_lower]
        
        # Partial match
        for cached_name, device_info in self.devices.items():
            if device_name_lower in cached_name or cached_name in device_name_lower:
                return device_info
        
        # Try matching with original name
        for cached_name, device_info in self.devices.items():
            original_name = device_info.get("name", "").lower()
            if device_name_lower in original_name or original_name in device_name_lower:
                return device_info
        
        # Enhanced matching for curtain/blind devices
        curtain_keywords = ["curtain", "curtains", "blind", "blinds", "shade", "shades"]
        blind_keywords = ["窗帘", "百叶窗", "遮阳帘", "卷帘"]
        
        # If user said a curtain keyword, look for blind devices
        if any(keyword in device_name_lower for keyword in curtain_keywords):
            for cached_name, device_info in self.devices.items():
                if device_info.get("is_blind", False):
                    # Check if device name contains blind-related keywords
                    original_name = device_info.get("name", "").lower()
                    if any(keyword in original_name for keyword in blind_keywords):
                        logging.info(f"Matched '{device_name}' to blind device '{device_info['name']}' via keyword matching")
                        return device_info
                    
                    # Check category
                    if device_info.get("category") in ["cl", "clkg", "curtain", "blind"]:
                        logging.info(f"Matched '{device_name}' to blind device '{device_info['name']}' via category matching")
                        return device_info
        
        # If still no match, try any blind device as fallback
        if any(keyword in device_name_lower for keyword in curtain_keywords):
            for cached_name, device_info in self.devices.items():
                if device_info.get("is_blind", False):
                    logging.info(f"Fallback matched '{device_name}' to blind device '{device_info['name']}'")
                    return device_info
        
        return None
    
    def _get_device_connection(self, device_name: str) -> Optional[tinytuya.Device]:
        """Get TinyTuya device connection by name"""
        device_name_lower = device_name.lower()
        
        # Try exact match first
        if device_name_lower in self.device_connections:
            return self.device_connections[device_name_lower]
        
        # Try fuzzy match
        device_info = self._find_device_by_name(device_name)
        if device_info:
            # Find the connection key that matches this device
            for conn_name, connection in self.device_connections.items():
                if self.devices[conn_name]["id"] == device_info["id"]:
                    return connection
        
        return None
    
    def _quick_connectivity_check(self, device_connection: tinytuya.Device, device_name: str) -> bool:
        """Quick connectivity check with short timeout"""
        try:
            # Try a simple status check with very short timeout
            device_connection.set_socketTimeout(3)  # 3 second timeout for quick check
            status = device_connection.status()
            
            if status is None:
                logging.warning(f"Device {device_name} returned no status (likely offline)")
                return False
            elif isinstance(status, dict) and status.get('Error'):
                logging.warning(f"Device {device_name} connectivity error: {status.get('Error')}")
                return False
            elif isinstance(status, dict) and 'dps' in status:
                logging.info(f"Device {device_name} is online and responsive")
                return True
            else:
                logging.warning(f"Device {device_name} returned unexpected status format: {status}")
                return False
                
        except Exception as e:
            logging.warning(f"Quick connectivity check failed for {device_name}: {e}")
            return False
    
    def _send_blind_command(self, device_name: str, command: str) -> bool:
        """Send command to blind device using local control"""
        device_connection = self._get_device_connection(device_name)
        device_info = self._find_device_by_name(device_name)
        
        if not device_connection or not device_info:
            logging.error(f"Device connection not found for {device_name}")
            return False
        
        if not device_info["is_blind"]:
            logging.error(f"Device {device_name} is not a blind/curtain")
            return False
        
        # Quick connectivity check first
        if not self._quick_connectivity_check(device_connection, device_name):
            logging.error(f"Device {device_name} is not reachable or offline")
            return False
        
        try:
            # Device is online, proceed with command
            logging.info(f"Sending {command} command to {device_name}")
            
            # Reset timeout for command execution
            device_connection.set_socketTimeout(5)
            
            # This device uses position-based control (DPS 101) instead of action commands
            # DPS 101: 0 = fully open, 100 = fully closed
            # This triggers the device to move to the specified position
            if command == "open":
                result = device_connection.set_value(101, 0)  # Move to fully open position
            elif command == "close":
                result = device_connection.set_value(101, 100)  # Move to fully closed position
            elif command == "stop":
                result = device_connection.set_value(102, "STOP")  # Send stop command
            else:
                logging.error(f"Unknown blind command: {command}")
                return False
            
            logging.info(f"Sent {command} command to {device_name}, result: {result}")
            
            # Check if command was successful
            # TinyTuya returns a dict with 'dps' and 't' keys on success, or None/Error on failure
            if result is not None and isinstance(result, dict) and ('dps' in result or 't' in result):
                logging.info(f"Successfully sent {command} command to {device_name}")
                return True
            elif result is None:
                # None result might still mean success for some devices, check status
                import time
                time.sleep(1)
                new_status = device_connection.status()
                if new_status and 'dps' in new_status:
                    logging.info(f"Command {command} sent successfully (verified by status check)")
                    return True
                else:
                    logging.error(f"Command {command} failed - no status response")
                    return False
            else:
                logging.error(f"Failed to send {command} command to {device_name}: {result}")
                return False
                
        except Exception as e:
            logging.error(f"Error sending command to {device_name}: {e}")
            return False
    
    def get_devices(self, format_type: str = "developer") -> Optional[Dict[str, Any]]:
        """Get list of available local Tuya devices"""
        try:
            if format_type == "jarvis":
                # Format for Jarvis conversation
                blinds = []
                other_devices = []
                
                for device_name, device_info in self.devices.items():
                    if device_info["is_blind"]:
                        blinds.append(device_info["name"])
                    else:
                        other_devices.append(device_info["name"])
                
                return {
                    "blinds": blinds,
                    "other_devices": other_devices
                }
            else:
                # Return developer format
                devices_list = []
                for device_name, device_info in self.devices.items():
                    # Test connection status
                    is_online = False
                    try:
                        if device_name in self.device_connections:
                            status = self.device_connections[device_name].status()
                            is_online = status is not None and 'dps' in status
                    except:
                        is_online = False
                    
                    devices_list.append({
                        "name": device_info["name"],
                        "id": device_info["id"],
                        "ip": device_info["ip"],
                        "category": device_info["category"],
                        "is_blind": device_info["is_blind"],
                        "online": is_online,
                        "model": device_info.get("model", ""),
                        "version": device_info.get("version", "3.3")
                    })
                
                return {
                    "devices": devices_list,
                    "total_count": len(devices_list)
                }
                
        except Exception as e:
            logging.error(f"Error getting Tuya devices: {e}")
            return {"error": str(e)}
    
    def open_blind(self, device_name: str) -> bool:
        """Open a blind by name"""
        return self._send_blind_command(device_name, "open")
    
    def close_blind(self, device_name: str) -> bool:
        """Close a blind by name"""
        return self._send_blind_command(device_name, "close")
    
    def stop_blind(self, device_name: str) -> bool:
        """Stop a blind by name"""
        return self._send_blind_command(device_name, "stop")
    
    def control_blind(self, device_name: str, action: str) -> bool:
        """Generic blind control method"""
        action_lower = action.lower()
        
        if action_lower in ["open", "up", "raise"]:
            return self.open_blind(device_name)
        elif action_lower in ["close", "down", "lower"]:
            return self.close_blind(device_name)
        elif action_lower in ["stop", "pause", "halt"]:
            return self.stop_blind(device_name)
        else:
            logging.error(f"Unknown blind action: {action}")
            return False
    
    def get_blind_status(self, device_name: str) -> Optional[Dict[str, Any]]:
        """Get current status of a blind device"""
        device_connection = self._get_device_connection(device_name)
        device_info = self._find_device_by_name(device_name)
        
        if not device_connection or not device_info:
            logging.error(f"Device connection not found for {device_name}")
            return {
                "name": device_info["name"] if device_info else device_name,
                "online": False,
                "error": "Device connection not found"
            }
        
        if not device_info["is_blind"]:
            logging.error(f"Device {device_name} is not a blind/curtain")
            return {
                "name": device_info["name"],
                "online": False,
                "error": "Device is not a blind/curtain"
            }
        
        # Quick connectivity check first
        if not self._quick_connectivity_check(device_connection, device_name):
            return {
                "name": device_info["name"],
                "online": False,
                "error": "Device is offline or unreachable"
            }
        
        try:
            # Device is online, get detailed status
            device_connection.set_socketTimeout(5)
            status = device_connection.status()
            
            if status and isinstance(status, dict) and 'dps' in status:
                dps = status['dps']
                return {
                    "name": device_info["name"],
                    "online": True,
                    "position": dps.get("101", 0),  # Position (0-100)
                    "control": dps.get("102", "STOP"),  # Control command
                    "moving": dps.get("103", False),  # Moving flag
                    "raw_dps": dps
                }
            else:
                return {
                    "name": device_info["name"],
                    "online": False,
                    "error": f"Invalid status response: {status}"
                }
        except Exception as e:
            logging.error(f"Error getting status for {device_name}: {e}")
            return {
                "name": device_info["name"],
                "online": False,
                "error": str(e)
            }
    
    def execute(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Standardized entry point for all TuyaSkill actions
        Expected payload format:
        {
            "skill": "TuyaSkill",
            "action": "open_blind",
            "params": {
                "device_name": "curtain"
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
                    "available_actions": ["get_devices", "open_blind", "close_blind", "stop_blind", "control_blind", "get_blind_status"]
                }
            
            # Execute the method
            method = getattr(self, action)
            
            # Handle methods that don't take parameters
            if action == "get_devices":
                format_type = params.get("format_type", "developer")
                result = method(format_type)
            else:
                # For blind control methods, extract device_name
                device_name = params.get("device_name")
                if not device_name:
                    return {
                        "success": False,
                        "error": "device_name parameter is required"
                    }
                
                # Handle control_blind which needs action parameter
                if action == "control_blind":
                    action_param = params.get("action")
                    if not action_param:
                        return {
                            "success": False,
                            "error": "action parameter is required for control_blind"
                        }
                    result = method(device_name, action_param)
                else:
                    result = method(device_name)
            
            # Return standardized response
            if action == "get_devices":
                return {
                    "success": True,
                    "action": action,
                    "result": result
                }
            elif action == "get_blind_status":
                return {
                    "success": result is not None,
                    "action": action,
                    "device_name": params.get("device_name"),
                    "result": result
                }
            else:
                return {
                    "success": result,
                    "action": action,
                    "device_name": params.get("device_name"),
                    "message": f"Blind control {'successful' if result else 'failed'}"
                }
                
        except Exception as e:
            logging.error(f"Error executing TuyaSkill action: {e}")
            return {
                "success": False,
                "error": str(e)
            }