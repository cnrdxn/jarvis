import json
import logging
from typing import Dict, List, Optional, Union
from govee_local_api import GoveeLocalAPI

from classes.Config import Config

# Configure logging for debugging Govee operations
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def format_device_info(device_data: Dict) -> str:
    """
    Format device information for readable output
    
    Args:
        device_data (Dict): Device information dictionary
        
    Returns:
        str: Formatted device information
    """
    if not device_data:
        return "No device information available"
    
    formatted = f"Device: {device_data.get('device_name', 'Unknown')}\n"
    formatted += f"ID: {device_data.get('device_id', 'Unknown')}\n"
    formatted += f"Model: {device_data.get('device_model', 'Unknown')}\n"
    formatted += f"Online: {'Yes' if device_data.get('online', False) else 'No'}\n"
    
    return formatted

class GoveeSkill:
    """
    GoveeSkill class for controlling Govee smart home devices via local API.
    
    This class provides methods to control Govee devices on the local network,
    including turning devices on/off, adjusting brightness, changing colors,
    and retrieving device status information.
    """
    
    def __init__(self) -> None:
        """
        Initialize the GoveeSkill with API configuration and device discovery.
        """
        # For now, using placeholder API key as requested
        # In production, this should come from Config class
        self.api_key = Config().get_key("API_KEYS", "govee")
        
        # Initialize the Govee Local API client
        if GoveeLocalAPI is None:
            print("[GOVEE SKILL] GoveeLocalAPI not available. Please install govee-local-api library.")
            self.api = None
            self.devices = {}
            return
            
        try:
            self.api = GoveeLocalAPI(api_key=self.api_key)
            self.devices = {}
            self._discover_devices()
        except Exception as e:
            print(f"[GOVEE SKILL] Failed to initialize Govee API: {e}")
            self.api = None
            self.devices = {}
    
    def _discover_devices(self) -> None:
        """
        Discover and cache all available Govee devices on the local network.
        This method is called during initialization to build the device registry.
        """
        if not self.api:
            print("[GOVEE SKILL] API not initialized, cannot discover devices")
            return
            
        try:
            discovered_devices = self.api.get_devices()
            for device in discovered_devices:
                device_id = device.get('device_id')
                if device_id:
                    self.devices[device_id] = device
                    print(f"[GOVEE SKILL] Discovered device: {device.get('device_name', 'Unknown')} (ID: {device_id})")
        except Exception as e:
            print(f"[GOVEE SKILL] Device discovery failed: {e}")
    
    def turn_device_on(self, device_id: str) -> bool:
        """
        Turn on a specific Govee device.
        
        Args:
            device_id (str): The unique identifier for the device
            
        Returns:
            bool: True if successful, False otherwise
        """
        if not self.api:
            print("[GOVEE SKILL] API not initialized")
            return False
            
        try:
            result = self.api.turn_on(device_id)
            if result:
                print(f"[GOVEE SKILL] Successfully turned on device {device_id}")
                return True
            else:
                print(f"[GOVEE SKILL] Failed to turn on device {device_id}")
                return False
        except Exception as e:
            print(f"[GOVEE SKILL] Error turning on device {device_id}: {e}")
            return False
    
    def turn_device_off(self, device_id: str) -> bool:
        """
        Turn off a specific Govee device.
        
        Args:
            device_id (str): The unique identifier for the device
            
        Returns:
            bool: True if successful, False otherwise
        """
        if not self.api:
            print("[GOVEE SKILL] API not initialized")
            return False
            
        try:
            result = self.api.turn_off(device_id)
            if result:
                print(f"[GOVEE SKILL] Successfully turned off device {device_id}")
                return True
            else:
                print(f"[GOVEE SKILL] Failed to turn off device {device_id}")
                return False
        except Exception as e:
            print(f"[GOVEE SKILL] Error turning off device {device_id}: {e}")
            return False
    
    def set_brightness(self, device_id: str, brightness: int) -> bool:
        """
        Set the brightness of a specific Govee device.
        
        Args:
            device_id (str): The unique identifier for the device
            brightness (int): Brightness level (0-100)
            
        Returns:
            bool: True if successful, False otherwise
        """
        if not self.api:
            print("[GOVEE SKILL] API not initialized")
            return False
            
        # Validate brightness range
        if not 0 <= brightness <= 100:
            print(f"[GOVEE SKILL] Invalid brightness value: {brightness}. Must be between 0-100")
            return False
            
        try:
            result = self.api.set_brightness(device_id, brightness)
            if result:
                print(f"[GOVEE SKILL] Successfully set brightness to {brightness}% for device {device_id}")
                return True
            else:
                print(f"[GOVEE SKILL] Failed to set brightness for device {device_id}")
                return False
        except Exception as e:
            print(f"[GOVEE SKILL] Error setting brightness for device {device_id}: {e}")
            return False
    
    def set_color(self, device_id: str, red: int, green: int, blue: int) -> bool:
        """
        Set the color of a specific Govee device.
        
        Args:
            device_id (str): The unique identifier for the device
            red (int): Red component (0-255)
            green (int): Green component (0-255) 
            blue (int): Blue component (0-255)
            
        Returns:
            bool: True if successful, False otherwise
        """
        if not self.api:
            print("[GOVEE SKILL] API not initialized")
            return False
            
        # Validate color values
        for color_val, color_name in [(red, "red"), (green, "green"), (blue, "blue")]:
            if not 0 <= color_val <= 255:
                print(f"[GOVEE SKILL] Invalid {color_name} value: {color_val}. Must be between 0-255")
                return False
                
        try:
            result = self.api.set_color(device_id, red, green, blue)
            if result:
                print(f"[GOVEE SKILL] Successfully set color to RGB({red},{green},{blue}) for device {device_id}")
                return True
            else:
                print(f"[GOVEE SKILL] Failed to set color for device {device_id}")
                return False
        except Exception as e:
            print(f"[GOVEE SKILL] Error setting color for device {device_id}: {e}")
            return False
    
    def get_device_status(self, device_id: str) -> Optional[Dict]:
        """
        Get the current status of a specific Govee device.
        
        Args:
            device_id (str): The unique identifier for the device
            
        Returns:
            Optional[Dict]: Device status information or None if failed
        """
        if not self.api:
            print("[GOVEE SKILL] API not initialized")
            return None
            
        try:
            status = self.api.get_device_state(device_id)
            if status:
                print(f"[GOVEE SKILL] Retrieved status for device {device_id}")
                return status
            else:
                print(f"[GOVEE SKILL] Failed to get status for device {device_id}")
                return None
        except Exception as e:
            print(f"[GOVEE SKILL] Error getting status for device {device_id}: {e}")
            return None
    
    def list_all_devices(self) -> List[Dict]:
        """
        Get a list of all discovered Govee devices.
        
        Returns:
            List[Dict]: List of device information dictionaries
        """
        return list(self.devices.values())
    
    def get_device_by_name(self, device_name: str) -> Optional[str]:
        """
        Find a device ID by its friendly name.
        
        Args:
            device_name (str): The friendly name of the device
            
        Returns:
            Optional[str]: Device ID if found, None otherwise
        """
        for device_id, device_info in self.devices.items():
            if device_info.get('device_name', '').lower() == device_name.lower():
                return device_id
        
        print(f"[GOVEE SKILL] Device with name '{device_name}' not found")
        return None
    
    def turn_on_by_name(self, device_name: str) -> bool:
        """
        Turn on a device by its friendly name.
        
        Args:
            device_name (str): The friendly name of the device
            
        Returns:
            bool: True if successful, False otherwise
        """
        device_id = self.get_device_by_name(device_name)
        if device_id:
            return self.turn_device_on(device_id)
        return False
    
    def turn_off_by_name(self, device_name: str) -> bool:
        """
        Turn off a device by its friendly name.
        
        Args:
            device_name (str): The friendly name of the device
            
        Returns:
            bool: True if successful, False otherwise
        """
        device_id = self.get_device_by_name(device_name)
        if device_id:
            return self.turn_device_off(device_id)
        return False
    
    def build_device_status_prompt(self, client_name: str) -> str:
        """
        Build a formatted prompt containing all device statuses for the LLM.
        This follows the pattern established by other skills in the project.
        
        Args:
            client_name (str): Name of the client requesting the information
            
        Returns:
            str: Formatted prompt with device status information
        """
        if not self.devices:
            prompt = "No Govee devices are currently available or discovered."
        else:
            prompt = "Current Govee device statuses:\n\n"
            for device_id, device_info in self.devices.items():
                status = self.get_device_status(device_id)
                prompt += f"Device: {device_info.get('device_name', 'Unknown')}\n"
                prompt += f"ID: {device_id}\n"
                prompt += f"Model: {device_info.get('device_model', 'Unknown')}\n"
                prompt += f"Online: {'Yes' if device_info.get('online', False) else 'No'}\n"
                
                if status:
                    prompt += f"Power: {'On' if status.get('power_on', False) else 'Off'}\n"
                    prompt += f"Brightness: {status.get('brightness', 'Unknown')}%\n"
                    color = status.get('color', {})
                    if color:
                        prompt += f"Color: RGB({color.get('red', 0)},{color.get('green', 0)},{color.get('blue', 0)})\n"
                
                prompt += "\n"
        
        print(f"[GOVEE SKILL] [CLIENT \"{client_name}\"] Govee device status prompt generated")
        return prompt