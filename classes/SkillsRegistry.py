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
        skill_classes = ['GoveeSkill', 'CalendarSkill', 'WeatherSkill']
        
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
        else:
            schema["description"] = f"Parameter for {method_name}"
        
        # Handle default values
        if param.default != inspect.Parameter.empty:
            if isinstance(param.default, str):
                schema["default"] = param.default
            elif isinstance(param.default, int):
                schema["default"] = param.default
        
        return schema
    
    def _generate_method_description(self, skill_name: str, method_name: str) -> str:
        """Generate human-readable description for methods"""
        descriptions = {
            # GoveeSkill methods
            "GoveeSkill_get_devices": "Get list of available smart home devices (plugs and LED strips)",
            "GoveeSkill_turn_on_device": "Turn on any smart home device by name (automatically detects if it's a plug, LED strip, or light)",
            "GoveeSkill_turn_off_device": "Turn off any smart home device by name (automatically detects if it's a plug, LED strip, or light)",
            # Legacy specific methods (kept for backwards compatibility)
            "GoveeSkill_turn_on_plug": "Turn on a smart plug device by name",
            "GoveeSkill_turn_off_plug": "Turn off a smart plug device by name", 
            "GoveeSkill_turn_on_led_strip": "Turn on an LED strip or light by name",
            "GoveeSkill_turn_off_led_strip": "Turn off an LED strip or light by name",
            
            # CalendarSkill methods
            "CalendarSkill_get_events_for_n_days": "Get calendar events for the next N days",
            "CalendarSkill_build_calendar_input_n_days": "Build formatted calendar summary for the next N days",
            
            # WeatherSkill methods
            "WeatherSkill_build_weather_input_today": "Get today's weather information for home and work locations"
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