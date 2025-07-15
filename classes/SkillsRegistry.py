import importlib
import inspect
import logging
from typing import Dict, List, Any, Optional

class SkillsRegistry:
    def __init__(self):
        self.skills = self._load_skills()
        self.function_tools = self._generate_function_tools()
        
    def _load_skills(self) -> Dict[str, Any]:
        """Dynamically import and instantiate all skill classes"""
        skills = {}
        skill_classes = ['GoveeSkill', 'CalendarSkill', 'WeatherSkill', 'NewsSkill', 'TuyaSkill']
        
        for skill_name in skill_classes:
            try:
                # Import the skill module
                module = importlib.import_module(f'skills.{skill_name}')
                
                # Get the class from the module - handle both patterns
                if hasattr(module, skill_name):
                    skill_class = getattr(module, skill_name)
                elif skill_name == 'CalendarSkill' and hasattr(module, 'Calendar'):
                    skill_class = getattr(module, 'Calendar')
                elif skill_name == 'WeatherSkill' and hasattr(module, 'Weather'):
                    skill_class = getattr(module, 'Weather')
                elif skill_name == 'NewsSkill' and hasattr(module, 'News'):
                    skill_class = getattr(module, 'News')
                elif skill_name == 'TuyaSkill' and hasattr(module, 'TuyaSkill'):
                    skill_class = getattr(module, 'TuyaSkill')
                else:
                    logging.error(f"Could not find class in {skill_name} module")
                    continue
                
                # Instantiate the skill
                skills[skill_name] = skill_class()
                logging.info(f"Successfully loaded {skill_name}")
                
            except Exception as e:
                logging.error(f"Failed to load skill {skill_name}: {e}")
                continue
        
        return skills
    
    def _generate_function_tools(self) -> List[Dict[str, Any]]:
        """Generate OpenAI function schemas from skill methods"""
        function_tools = []
        
        for skill_name, skill_instance in self.skills.items():
            # Get all public methods that aren't internal or execute
            methods = [
                method_name for method_name in dir(skill_instance)
                if not method_name.startswith('_') and 
                callable(getattr(skill_instance, method_name)) and
                method_name != 'execute'
            ]
            
            # For GoveeSkill, filter out specific device methods in favor of generic ones
            if skill_name == 'GoveeSkill':
                # Remove specific methods if generic ones exist
                if 'turn_on_device' in methods and 'turn_off_device' in methods:
                    methods = [m for m in methods if m not in [
                        'turn_on_plug', 'turn_off_plug', 
                        'turn_on_led_strip', 'turn_off_led_strip'
                    ]]
            
            for method_name in methods:
                method = getattr(skill_instance, method_name)
                function_schema = self._extract_method_signature(skill_name, method_name, method)
                if function_schema:
                    function_tools.append(function_schema)
        
        logging.info(f"Generated {len(function_tools)} function tools")
        return function_tools
    
    def _extract_method_signature(self, skill_name: str, method_name: str, method) -> Optional[Dict[str, Any]]:
        """Use introspection to extract method parameters and generate OpenAI function schema"""
        try:
            sig = inspect.signature(method)
            parameters = {}
            required = []
            
            for param_name, param in sig.parameters.items():
                # Skip 'self' parameter
                if param_name == 'self':
                    continue
                
                # Determine parameter type and properties
                param_schema = self._get_parameter_schema(param_name, param, skill_name, method_name)
                if param_schema:
                    parameters[param_name] = param_schema
                    
                    # If no default value, it's required
                    if param.default == inspect.Parameter.empty:
                        required.append(param_name)
            
            # Generate description based on skill and method
            description = self._generate_method_description(skill_name, method_name)
            
            return {
                "type": "function",
                "function": {
                    "name": f"{skill_name}_{method_name}",
                    "description": description,
                    "parameters": {
                        "type": "object",
                        "properties": parameters,
                        "required": required
                    }
                }
            }
            
        except Exception as e:
            logging.error(f"Failed to extract signature for {skill_name}.{method_name}: {e}")
            return None
    
    def _get_parameter_schema(self, param_name: str, param: inspect.Parameter, skill_name: str, method_name: str) -> Dict[str, Any]:
        """Generate parameter schema based on parameter name and context"""
        schema = {"type": "string"}
        
        # Determine type and description based on parameter name and context
        if param_name == "device_name":
            if skill_name == "GoveeSkill":
                # Get actual device names from GoveeSkill cache
                device_names = self._get_govee_device_names()
                if device_names:
                    schema["description"] = f"Name of the smart home device. Available devices: {', '.join(device_names)}"
                    schema["enum"] = device_names
                else:
                    schema["description"] = "Name of the smart home device (e.g., 'living room lamp', 'bedroom lights')"
            elif skill_name == "TuyaSkill":
                # Get actual device names from TuyaSkill cache
                device_names = self._get_tuya_device_names()
                if device_names:
                    schema["description"] = f"Name of the Tuya smart device. Available devices: {', '.join(device_names)}"
                    schema["enum"] = device_names
                else:
                    schema["description"] = "Name of the Tuya smart device (e.g., 'bedroom blind', 'living room curtain')"
            else:
                schema["description"] = "Name of the smart home device (e.g., 'living room lamp', 'bedroom lights')"
        elif param_name == "num_days":
            schema = {
                "type": "integer",
                "description": "Number of days to get calendar events for",
                "minimum": 1,
                "maximum": 30
            }
        elif param_name == "client_name":
            schema["description"] = "Name of the client/user requesting the information"
        elif param_name == "format_type":
            schema = {
                "type": "string",
                "description": "Format type for device listing",
                "enum": ["developer", "jarvis"]
            }
        elif param_name == "keyword":
            schema["description"] = "Keyword to search for in news headlines (e.g., 'tech', 'Trump', 'sports'). Leave empty for general top headlines."
        elif param_name == "num_stories":
            schema = {
                "type": "integer",
                "description": "Number of news stories to return",
                "minimum": 1,
                "maximum": 20,
                "default": 3
            }
        elif param_name == "country":
            schema = {
                "type": "string",
                "description": "Country code for news (e.g., 'us', 'gb', 'ca'). Always default to 'us' unless otherwise specified.",
                "default": "us"
            }
        elif param_name == "action" and skill_name == "TuyaSkill":
            schema = {
                "type": "string",
                "description": "Action to perform on the blind",
                "enum": ["open", "close", "stop", "up", "down", "raise", "lower", "pause", "halt"]
            }
        else:
            schema["description"] = f"Parameter for {method_name}"
        
        # Handle default values
        if param.default != inspect.Parameter.empty:
            if isinstance(param.default, str):
                schema["default"] = param.default
            elif isinstance(param.default, int):
                schema["default"] = param.default
        
        return schema
    
    def _get_govee_device_names(self) -> List[str]:
        """Get available device names from GoveeSkill cache"""
        try:
            if 'GoveeSkill' in self.skills:
                govee_skill = self.skills['GoveeSkill']
                if hasattr(govee_skill, 'device_cache') and govee_skill.device_cache:
                    # Return the actual device names from the cache
                    return list(govee_skill.device_cache.keys())
        except Exception as e:
            logging.error(f"Failed to get Govee device names: {e}")
        return []
    
    def _get_tuya_device_names(self) -> List[str]:
        """Get available device names from TuyaSkill cache"""
        try:
            if 'TuyaSkill' in self.skills:
                tuya_skill = self.skills['TuyaSkill']
                if hasattr(tuya_skill, 'device_cache') and tuya_skill.device_cache:
                    # Return the actual device names from the cache
                    return list(tuya_skill.device_cache.keys())
        except Exception as e:
            logging.error(f"Failed to get Tuya device names: {e}")
        return []
    
    def _generate_method_description(self, skill_name: str, method_name: str) -> str:
        """Generate human-readable description for methods"""
        # For GoveeSkill device control methods, include actual device names
        if skill_name == "GoveeSkill" and method_name in ["turn_on_device", "turn_off_device", "turn_on_plug", "turn_off_plug", "turn_on_led_strip", "turn_off_led_strip"]:
            device_names = self._get_govee_device_names()
            device_list = f" Available devices: {', '.join(device_names)}" if device_names else ""
            
            if method_name == "turn_on_device":
                return f"Turn on any smart home device by name (automatically detects if it's a plug, LED strip, or light).{device_list}"
            elif method_name == "turn_off_device":
                return f"Turn off any smart home device by name (automatically detects if it's a plug, LED strip, or light).{device_list}"
            elif method_name == "turn_on_plug":
                return f"Turn on a smart plug device by name.{device_list}"
            elif method_name == "turn_off_plug":
                return f"Turn off a smart plug device by name.{device_list}"
            elif method_name == "turn_on_led_strip":
                return f"Turn on an LED strip or light by name.{device_list}"
            elif method_name == "turn_off_led_strip":
                return f"Turn off an LED strip or light by name.{device_list}"
        
        # For TuyaSkill blind control methods, include actual device names
        if skill_name == "TuyaSkill":
            device_names = self._get_tuya_device_names()
            device_list = f" Available devices: {', '.join(device_names)}" if device_names else ""
            
            if method_name == "open_blind":
                return f"Open a smart blind or curtain by name.{device_list}"
            elif method_name == "close_blind":
                return f"Close a smart blind or curtain by name.{device_list}"
            elif method_name == "stop_blind":
                return f"Stop a smart blind or curtain by name.{device_list}"
            elif method_name == "control_blind":
                return f"Control a smart blind or curtain with specific action (open/close/stop).{device_list}"
            elif method_name == "get_blind_status":
                return f"Get current status and position of a smart blind or curtain by name.{device_list}"
        
        # Fallback to static descriptions for other methods
        descriptions = {
            # GoveeSkill methods  
            "GoveeSkill_get_devices": "Get list of available smart home devices (plugs and LED strips)",
            
            # CalendarSkill methods
            "CalendarSkill_get_events_for_n_days": "Get calendar events for the next N days",
            "CalendarSkill_build_calendar_input_n_days": "Build formatted calendar summary for the next N days. Default to this unless it seems like the request mentions get_events_for_n_days by name",
            
            # WeatherSkill methods
            "WeatherSkill_build_weather_input_today": "Get today's weather information for home and work locations",
            
            # NewsSkill methods
            "NewsSkill_get_news_headlines_voice": "Get news headlines formatted for natural voice conversation (returns prompt for you to speak naturally about the news). Default to this all the time",
            "NewsSkill_get_news_headlines_display": "Get news headlines with links formatted for display. Use this only when 'NewsSkill_get_news_headlines_display' is mentioned.",
            
            # TuyaSkill methods
            "TuyaSkill_get_devices": "Get list of available Tuya smart devices (blinds, curtains, and other devices)",
            "TuyaSkill_open_blind": "Open a smart blind or curtain by name",
            "TuyaSkill_close_blind": "Close a smart blind or curtain by name", 
            "TuyaSkill_stop_blind": "Stop a smart blind or curtain by name",
            "TuyaSkill_control_blind": "Control a smart blind or curtain with specific action (open/close/stop)",
            "TuyaSkill_get_blind_status": "Get current status and position of a smart blind or curtain by name"
        }
        
        key = f"{skill_name}_{method_name}"
        return descriptions.get(key, f"Execute {method_name} from {skill_name}")
    
    def execute_function(self, function_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Route function calls to appropriate skill methods"""
        try:
            # Parse function name to get skill and method
            parts = function_name.split('_', 1)
            if len(parts) != 2:
                return {
                    "success": False,
                    "error": f"Invalid function name format: {function_name}"
                }
            
            skill_name, method_name = parts
            
            # Get the skill instance
            if skill_name not in self.skills:
                return {
                    "success": False,
                    "error": f"Skill {skill_name} not found"
                }
            
            skill_instance = self.skills[skill_name]
            
            # Check if method exists
            if not hasattr(skill_instance, method_name):
                return {
                    "success": False,
                    "error": f"Method {method_name} not found in {skill_name}"
                }
            
            # Execute the method
            method = getattr(skill_instance, method_name)
            
            # Call method with arguments
            if arguments:
                result = method(**arguments)
            else:
                result = method()
            
            # For methods that return boolean (device control), wrap in standard response
            if isinstance(result, bool):
                return {
                    "success": result,
                    "message": f"{method_name} {'successful' if result else 'failed'}",
                    "result": result
                }
            # For methods that return data (get_devices, calendar, weather)
            else:
                return {
                    "success": True,
                    "message": f"{method_name} completed successfully",
                    "result": result
                }
                
        except TypeError as e:
            # Handle parameter mismatch
            return {
                "success": False,
                "error": f"Parameter error for {function_name}: {str(e)}"
            }
        except Exception as e:
            logging.error(f"Error executing function {function_name}: {e}")
            return {
                "success": False,
                "error": f"Execution error: {str(e)}"
            }